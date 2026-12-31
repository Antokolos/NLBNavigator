#include "nlb/domain/PlayerEngine.h"

#include "nlb/api/NonLinearBook.h"
#include "nlb/api/Page.h"
#include "nlb/api/Obj.h"
#include "nlb/api/Link.h"
#include "nlb/api/Modification.h"
#include "nlb/api/ModifyingItem.h"
#include "nlb/api/Variable.h"
#include "nlb/api/SpecialVariablesNameHelper.h"
#include "nlb/api/Theme.h"
#include "nlb/util/MultiLangString.h"
#include "nlb/exception/NLBExceptions.h"

#include <algorithm>
#include <set>
#include <cmath>
#include "nlb/api/Coords.h"
#include <ctime>
#include <filesystem>
#include <fstream>
#include "nlb/util/FileUtils.h"
#include <sstream>

namespace {
/// Защита от бесконечной цепочки автоматических переходов за одну команду игрока
const int MAX_TRANSITIONS_PER_COMMAND = 1000;

std::string trim(const std::string& s) {
    const auto b = s.find_first_not_of(" \t\r\n");
    if (b == std::string::npos) return "";
    const auto e = s.find_last_not_of(" \t\r\n");
    return s.substr(b, e - b + 1);
}

/// Текст для показа: '^' — перевод строки INSTEAD; хвостовые пробелы и переводы строк убираются
std::string displayText(const std::string& s) {
    std::string r = s;
    std::replace(r.begin(), r.end(), '^', '\n');
    const auto e = r.find_last_not_of(" \t\r\n");
    return e == std::string::npos ? std::string() : r.substr(0, e + 1);
}

/// Слова текста через один пробел ('^' и любые пробелы между ними — один пробел): для сравнения
/// текстов без учёта разметки строк
std::string plainWords(const std::string& s) {
    std::string r;
    bool space = false;
    for (char c : s) {
        if (c == '^' || c == ' ' || c == '\t' || c == '\r' || c == '\n') {
            space = !r.empty();
        } else {
            if (space) r += ' ';
            space = false;
            r += c;
        }
    }
    return r;
}

/// Часть сцены STANDARD (описание комнаты, ответ, вывод enter): как displayText, но «^» в конце
/// остаются переводами строк — пустыми абзацами в конце. INSTEAD склеивает части сцены через «^»
/// (iface.fmt, stead.go), и текст, кончающийся на «^», даёт пустую строку перед следующей частью;
/// следующий ответ (p() через пробел) продолжает с новой строки
std::string sceneText(const std::string& s) {
    std::string r = s;
    std::replace(r.begin(), r.end(), '^', '\n');
    const auto e = r.find_last_not_of(" \t\r\n");
    if (e == std::string::npos) return std::string();
    const size_t breaks = std::count(r.begin() + e + 1, r.end(), '\n');
    return r.substr(0, e + 1) + std::string(breaks, '\n');
}

/// STEAD_OBJ_PATTERN = \{(.*)\} (жадный): в dsc объекта ссылка-метка {текст} — то, по чему щёлкают
bool findInteractionMark(const std::string& s, size_t& open, size_t& close) {
    open = s.find('{');
    close = s.rfind('}');
    return open != std::string::npos && close != std::string::npos && close > open;
}

/// Метки взаимодействия в выводимом тексте (dsc, напечатанный PDSC и т.п.): {метка} -> [метка],
/// пустая {} (щелчок по картинке) убирается
std::string replaceInteractionMarks(const std::string& s) {
    size_t open, close;
    if (!findInteractionMark(s, open, close)) {
        return s;
    }
    std::string label = trim(s.substr(open + 1, close - open - 1));
    // {id|метка} (вывод PDSC) — показывается только метка
    const size_t bar = label.find('|');
    if (bar != std::string::npos && bar > 0 && label.substr(0, bar).find(' ') == std::string::npos) {
        label = trim(label.substr(bar + 1));
    }
    return s.substr(0, open) + (label.empty() ? "" : "[" + label + "]") + s.substr(close + 1);
}

/// Текст — одна метка без текста ({id|} вывода PDSC): ссылка-картинка
bool isImageOnlyMark(const std::string& s) {
    const size_t open = s.find('{');
    return open != std::string::npos && s.find('}', open) != std::string::npos;
}

/// ExportManager.determineTrivialStatus(Link)
bool isTrivial(const MultiLangString& texts, const MultiLangString& altTexts, bool autoFlag) {
    return (texts == Link::DEFAULT_TEXT && altTexts == Link::DEFAULT_ALT_TEXT) || autoFlag;
}

/// LinkLw.getId(): parent_target_mplLinkId_Type
std::string lwId(const std::string& parentId, const std::string& target,
                 const std::string& mplLinkId, const char* type) {
    return parentId + "_" + target + "_" + mplLinkId + "_" + type;
}
}

PlayerEngine::PlayerEngine(NonLinearBook* rootBook, const Settings& settings)
    : m_rootBook(rootBook), m_settings(settings) {
    createState();
    // Тексты по умолчанию — из настроек экспорта (nlb.json, как config.xml NLB: export/texts)
    const auto& texts = PropertyManager::getSettings().getDefaultConfig().getExport().getTexts(rootBook ? rootBook->getLanguage() : "en");
    if (m_settings.gameInvText.empty()) m_settings.gameInvText = texts.inv;
    if (m_settings.gameNouseText.empty()) m_settings.gameNouseText = texts.nouse;
}

void PlayerEngine::createState() {
    m_interpreter.reset();
    m_context = std::make_unique<PlayerContext>(m_rootBook, m_settings.randomSeed);
    m_context->setDeterministic(m_settings.deterministic, m_settings.deterministicStart);
    if (!m_settings.achievementsPath.empty()) {
        m_context->setAchievementsStorage(m_settings.achievementsPath);
    }
    m_interpreter = std::make_unique<ModificationInterpreter>(m_rootBook, *m_context);
    m_interpreter->setExternalCallHandler([this](const std::string& name, Modification::Type) {
        if (!m_isExternalGame || !m_isExternalGame(name)) {
            return false;
        }
        // Как walk(game_room) внутри enter: остальные модификации выполняются, а управление
        // уходит игре, когда текущая команда игрока закончится
        m_pendingExternalGame = name;
        return true;
    });
    m_externalGame.reset();
    m_pendingExternalGame.reset();
    m_page = nullptr;
    m_book = nullptr;
    m_currentMusic.clear();
    m_preservedRoots.clear();
    m_preservedImagesShown.clear();
    m_snapshot.clear();
}

void PlayerEngine::restart() {
    // Новая игра — в тишине: игравшая музыка останавливается, музыка стартовой страницы
    // (если есть) придёт следом. Иначе AudioDirector доиграл бы прежнюю дорожку
    m_uiState.clear();  // состояние экрана прежней игры не переносится в новую
    const bool musicPlaying = !m_currentMusic.empty();
    createState();
    if (musicPlaying) {
        m_events.push_back({Event::Kind::Music, ""});
    }
    start();
}

bool PlayerEngine::isVnPage(const Page* page) const {
    if (!page) {
        return false;
    }
    const Theme theme = page->getEffectiveTheme();
    // VNSTEADExportManager.isVN: theme != STANDARD; STEADExportManager.isVN: theme == VN
    return m_settings.exportMode == ExportMode::VN ? theme != Theme::STANDARD : theme == Theme::VN;
}

// ============================================================================ команды игрока

void PlayerEngine::start(const std::string& pageId) {
    m_transitions = 0;
    m_actionCountDiffPrev = 0;
    walkTo(pageId.empty() ? m_rootBook->getStartPoint() : pageId, false);
    settle(false);
}

bool PlayerEngine::choose(size_t choiceIndex) {
    if (m_externalGame || !m_page) {
        return false;
    }
    beginCommand();
    const std::vector<PlayerLink> choices = availableChoices();
    if (choiceIndex >= choices.size()) {
        return false;
    }
    m_transitions = 0;
    // Клик по ссылке — xact в отдельную комнату ссылки: s = комната ссылки, f.autowired = nil
    followLink(choices[choiceIndex], false);
    settle(false);
    return true;
}

bool PlayerEngine::actOnObject(const std::string& instanceId) {
    if (m_externalGame || !m_page || !(isOnScene(instanceId) || isLinkedInText(instanceId))) {
        return false;
    }
    std::string target = instanceId;
    const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
    if (!obj) {
        return false;
    }
    // morphover (графические кнопки VN): под курсором объект заменяется своим «наведённым»
    // вариантом, и щёлкают уже по нему. В консоли наведения нет — щелчок сразу уходит ему
    // morphover хранит id переменной с именем объекта (ObjImpl.getMorphOverObj)
    if (const Obj* over = obj->getMorphOverId().empty() ? nullptr : obj->getMorphOverObj()) {
        if (m_interpreter->isObjEnabled(over->getId())) {
            obj = over;
            target = over->getId();
        }
    }
    beginCommand();
    m_transitions = 0;
    m_context->countIncrement(PlayerContext::CountAct);
    const std::string& instance = target;
    // Щелчок по графическому объекту VN вызывает act напрямую (gobj.onclick в INSTEAD).
    const bool graphicalActivation = isVnPage(m_page) && obj->isGraphical();
    if (obj->isTakable() && !graphicalActivation) {
        // decorateObjTak: tak = act(); затем либо взять общий объект, либо этот (return true -> take)
        m_interpreter->objActA(instance);
        const Obj* common = m_interpreter->commonOf(obj);
        const std::string toTake = (common && common->isTakable()) ? common->getId() : instance;
        // take() в STEAD: remove(obj, here()) — объект ищется в текущей комнате (here():srch,
        // в том числе во вложенных объектах) и убирается оттуда, где найден. Объект может лежать
        // и в других контейнерах (ADD не убирает из прежнего места) — там он остаётся
        std::string owner;
        if (m_context->containerHas(m_page->getId(), toTake)) {
            owner = m_page->getId();
        } else {
            for (const auto& visible : sceneObjects()) {
                if (m_context->containerHas(visible, toTake)) { owner = visible; break; }
            }
        }
        if (owner.empty()) owner = m_context->containerOf(toTake);
        if (!owner.empty() && m_context->containerHas(owner, toTake)) {
            m_context->containerRemove(owner, toTake);
        }
        m_context->inventoryAdd(toTake);
    } else {
        m_interpreter->objActA(instance);
    }
    flushOutput(false);
    finishAction();
    return true;
}

bool PlayerEngine::isMenuItem(const std::string& instanceId) const {
    const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
    return obj && !obj->isGraphical() && objKind(obj) == ObjKind::Menu;
}

bool PlayerEngine::clickInventory(const std::string& instanceId) {
    if (m_externalGame || !m_page || !isInInventoryTree(instanceId)) {
        return false;
    }
    beginCommand();
    m_transitions = 0;
    m_context->countIncrement(PlayerContext::CountInv);
    const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
    // decorateObjInv (MENU): menu = act(s) — действие объекта; STAT — только показ значения
    if (obj && objKind(obj) != ObjKind::Obj) {
        if (objKind(obj) == ObjKind::Menu) {
            m_interpreter->objActA(instanceId);
        }
        flushOutput(false);
        finishAction();
        return true;
    }
    // decorateObjInv (OBJ): inv = use(s, s); без текста INSTEAD показывает game.inv
    bool printed = false;
    if (obj) {
        printed = m_interpreter->objUseA(instanceId, instanceId, instanceId);
        const Obj* common = m_interpreter->commonOf(obj);
        if (common) {
            if (printed) {
                m_interpreter->objUseF(common->getId(), instanceId, instanceId);
            } else {
                printed = m_interpreter->objUseA(common->getId(), instanceId, instanceId);
            }
        }
    }
    if (!printed) {
        m_context->emit(PlayerContext::OutputKind::Text, m_settings.gameInvText);
    }
    flushOutput(false);
    finishAction();
    return true;
}

bool PlayerEngine::isSceneUse(const std::string& instanceId) const {
    const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
    if (!obj || obj->isTakable()) return false;
    for (const Link* link : obj->getLinks()) {
        if (!link->isDeleted()) return true;
    }
    return false;
}

bool PlayerEngine::isLinkedInText(const std::string& instanceId) const {
    const std::string mark = "{" + instanceId + "|";
    for (const auto* texts : {&m_reactionText, &m_pageModText}) {
        for (const auto& text : *texts) {
            if (text.find(mark) != std::string::npos) return true;
        }
    }
    return false;
}

bool PlayerEngine::use(const std::string& sourceInstanceId, const std::string& targetInstanceId) {
    if (m_externalGame || !m_page || !(isInInventoryTree(sourceInstanceId) || isSceneUse(sourceInstanceId))) {
        return false;
    }
    const bool targetVisible = isInInventoryTree(targetInstanceId)
        || isOnScene(targetInstanceId) || isLinkedInText(targetInstanceId);
    const Obj* source = m_interpreter->findObj(m_context->protoOf(sourceInstanceId));
    const Obj* target = m_interpreter->findObj(m_context->protoOf(targetInstanceId));
    if (!targetVisible || !source || !target) {
        return false;
    }
    beginCommand();
    m_transitions = 0;
    m_context->countIncrement(PlayerContext::CountUse);
    // decorateObjUseStart: use(s, w) = s:usea(w, w) + общий объект (usef, если текст уже был)
    bool printed = m_interpreter->objUseA(sourceInstanceId, targetInstanceId, targetInstanceId);
    if (const Obj* common = m_interpreter->commonOf(source)) {
        if (printed) {
            m_interpreter->objUseF(common->getId(), targetInstanceId, targetInstanceId);
        } else {
            printed = m_interpreter->objUseA(common->getId(), targetInstanceId, targetInstanceId);
        }
    }
    // used(s, w) цели: если у цели есть общий объект — w:usea(common, s)
    if (!printed) {
        if (const Obj* targetCommon = m_interpreter->commonOf(target)) {
            printed = m_interpreter->objUseA(sourceInstanceId, targetCommon->getId(), targetInstanceId);
        }
    }
    // Ничего не произошло: nouse объекта или game.nouse
    if (!printed) {
        m_context->emit(PlayerContext::OutputKind::Text, nouseText(sourceInstanceId));
    }
    flushOutput(false);
    finishAction();
    return true;
}

// ============================================================================ ссылки

std::string PlayerEngine::moduleConstraintText(NonLinearBook* book) const {
    Page* modulePage = book ? book->getParentPage() : nullptr;
    if (!modulePage || modulePage->getModuleConstrId().empty()) {
        return "";
    }
    NonLinearBook* parentBook = m_interpreter->bookOfPage(modulePage->getId());
    Variable* v = parentBook->getVariableById(modulePage->getModuleConstrId());
    return (v && !v->isDeleted()) ? trim(v->getValue()) : "";
}

std::vector<PlayerEngine::LinkInfo> PlayerEngine::linksOf(const std::string& pageId) const {
    static const char* KINDS[] = {"Normal", "Traverse", "Return", "AutowiredIn", "AutowiredOut"};
    std::vector<LinkInfo> result;
    for (const PlayerLink& link : buildLinks(m_interpreter->findPage(pageId))) {
        result.push_back({KINDS[static_cast<int>(link.kind)], link.target, link.text, link.autoFlag});
    }
    return result;
}

std::vector<PlayerEngine::PlayerLink> PlayerEngine::buildLinks(Page* page) const {
    std::vector<PlayerLink> result;
    if (!page) {
        return result;
    }
    NonLinearBook* book = m_interpreter->bookOfPage(page->getId());
    const std::string& pageId = page->getId();

    // 1. Собственные ссылки страницы
    for (Link* link : page->getLinks()) {
        if (link->isDeleted()) continue;
        PlayerLink pl;
        pl.kind = LinkKind::Normal;
        pl.id = link->getId();
        pl.target = link->getTarget();
        pl.text = link->getText();
        pl.altText = link->getAltText();
        pl.constrId = link->getConstrId();
        pl.varId = link->getVarId();
        pl.autoFlag = link->isAuto();
        pl.needsAction = link->isNeedsAction();
        pl.once = link->isOnce();
        pl.display = link->getKind();
        pl.positive = link->isPositiveConstraint();
        pl.obeyModule = link->isObeyToModuleConstraint();
        pl.modifications = static_cast<const ModifyingItem*>(link)->getModifications();
        pl.trivial = isTrivial(link->getTexts(), link->getAltTexts(), pl.autoFlag);
        result.push_back(pl);
    }

    // 2. Traverse: вход в модуль страницы
    NonLinearBook* module = page->getModule();
    if (module && !module->isEmpty()) {
        PlayerLink pl;
        pl.kind = LinkKind::Traverse;
        pl.target = module->getStartPoint();
        pl.id = lwId(pageId, pl.target, "", "Traverse");
        pl.text = page->getTraverseText();
        pl.constrId = page->getModuleConstrId();
        pl.autoFlag = page->isAutoTraverse();
        pl.needsAction = page->isNeedsAction();
        pl.trivial = isTrivial(page->getTraverseTexts(), Link::DEFAULT_ALT_TEXT, pl.autoFlag);
        result.push_back(pl);
    }

    // 3. Return: выход из модуля
    Page* modulePage = book ? book->getParentPage() : nullptr;
    if (modulePage && page->shouldReturn()) {
        if (page->isUseMPL()) {
            for (Link* link : modulePage->getLinks()) {
                if (link->isDeleted()) continue;
                PlayerLink pl;
                pl.kind = LinkKind::Return;
                pl.target = link->getTarget();
                pl.id = lwId(pageId, pl.target, link->getId(), "Return");
                pl.text = link->getText();
                pl.altText = link->getAltText();
                pl.constrId = link->getConstrId();
                pl.varId = link->getVarId();
                pl.autoFlag = link->isAuto();
                pl.needsAction = link->isNeedsAction();
                pl.once = link->isOnce();
                pl.display = link->getKind();
                pl.positive = link->isPositiveConstraint();
                pl.modifications = static_cast<const ModifyingItem*>(link)->getModifications();
                pl.trivial = isTrivial(link->getTexts(), link->getAltTexts(), pl.autoFlag);
                result.push_back(pl);
            }
        } else {
            // Ограничение возврата — NOT(модульное ограничение) для нелистовых страниц
            PlayerLink pl;
            pl.kind = LinkKind::Return;
            pl.target = page->getReturnPageId().empty() ? modulePage->getId() : page->getReturnPageId();
            pl.id = lwId(pageId, pl.target, "", "Return");
            pl.text = page->getReturnText();
            pl.autoFlag = page->isAutoReturn();
            pl.positive = modulePage->getModuleConstrId().empty();
            pl.obeyModule = !page->isLeaf();
            pl.trivial = isTrivial(page->getReturnTexts(), Link::DEFAULT_ALT_TEXT, pl.autoFlag);
            result.push_back(pl);
        }
    }

    // 4. AutowiredOut: из autowired-страницы обратно на обычные страницы
    if (page->isAutowire()) {
        const auto targets = page->isGlobalAutowire() ? book->getDownwardPagesHeirarchy() : book->getPages();
        for (const auto& [targetId, target] : targets) {
            if (target->isDeleted() || target->isAutowire()) continue;
            PlayerLink pl;
            pl.kind = LinkKind::AutowiredOut;
            pl.target = targetId;
            pl.id = lwId(pageId, targetId, "", "AutowiredOut");
            pl.text = page->getAutowireOutText();
            pl.constrId = NonLinearBook::LC_VARID_PREFIX + pageId + NonLinearBook::LC_VARID_SEPARATOR_OUT + targetId;
            pl.autoFlag = page->isAutoOut();
            // LinkLw: модификация "W_T := FALSE"
            pl.autowiredVarId = pageId + "_" + targetId;
            pl.autowiredValue = false;
            pl.trivial = isTrivial(page->getAutowireOutTexts(), Link::DEFAULT_ALT_TEXT, pl.autoFlag);
            result.push_back(pl);
        }
    }

    // 5. AutowiredIn: на autowired-страницы (с autowired-страниц — только при fullAutowire)
    if (book->isFullAutowire() || !page->isAutowire()) {
        std::vector<std::string> autowiredIds = book->getAutowiredPagesIds();
        for (const auto& id : book->getParentGlobalAutowiredPagesIds()) {
            autowiredIds.push_back(id);
        }
        for (const auto& autowiredId : autowiredIds) {
            if (autowiredId == pageId) continue;
            Page* autowired = m_interpreter->findPage(autowiredId);
            if (!autowired) continue;
            PlayerLink pl;
            pl.kind = LinkKind::AutowiredIn;
            pl.target = autowiredId;
            pl.id = lwId(pageId, autowiredId, "", "AutowiredIn");
            pl.text = autowired->getAutowireInText();
            pl.constrId = autowired->getAutowireInConstrId();
            pl.autoFlag = autowired->isAutoIn();
            pl.needsAction = autowired->isNeedsAction();
            // LinkLw: "W_P := TRUE", только если исходная страница сама не autowired
            if (!page->isAutowire()) {
                pl.autowiredVarId = autowiredId + "_" + pageId;
                pl.autowiredValue = true;
            }
            pl.trivial = isTrivial(autowired->getAutowireInTexts(), Link::DEFAULT_ALT_TEXT, pl.autoFlag);
            result.push_back(pl);
        }
    }
    return result;
}

bool PlayerEngine::isLinkAvailable(const PlayerLink& link) const {
    // ExportManager.translateConstraintBody
    std::string constraint;
    if (!link.constrId.empty()) {
        Variable* c = m_book->getVariableById(link.constrId);
        if (c && !c->isDeleted()) constraint = trim(c->getValue());
    }
    const std::string moduleText = link.obeyModule ? moduleConstraintText(m_book) : "";
    const std::string additional = link.once
        ? "!" + SpecialVariablesNameHelper::decorateLinkVisitStateVar(link.id) : "";
    if (constraint.empty() && moduleText.empty() && additional.empty()) {
        return true;  // ссылка без ограничений
    }
    std::string body = !moduleText.empty()
        ? (!constraint.empty() ? "(" + moduleText + ")&&(" + constraint + ")" : moduleText)
        : constraint;
    if (!additional.empty()) {
        body = body.empty() ? additional : "(" + additional + ")&&(" + body + ")";
    }
    const bool value = ModificationInterpreter::isTruthy(m_interpreter->evaluate(body));
    return link.positive ? value : !value;
}

std::vector<PlayerEngine::PlayerLink> PlayerEngine::availableChoices() const {
    std::vector<PlayerLink> result;
    const std::vector<PlayerLink> links = buildLinks();
    // VN: если все ссылки страницы тривиальны, экран выбора сам исполняет первую доступную
    // (vn_choices.enter: if <ограничение> then ... return end) — игроку остаётся только «Далее»
    const bool trivialPage = isVnPage(m_page) && !links.empty()
        && std::all_of(links.begin(), links.end(), [](const PlayerLink& l) { return l.trivial; });
    for (const PlayerLink& link : links) {
        if (link.autoFlag || !isLinkAvailable(link)) {
            continue;
        }
        result.push_back(link);
        if (trivialPage) {
            break;
        }
    }
    return result;
}

bool PlayerEngine::hasAction() {
    // STEAD has_action(): _action_count_diff >= _needs_action_count -> count_reset
    if (m_context->countGet(0) < m_settings.needsActionCount) {
        return false;
    }
    m_context->countReset();
    return true;
}

void PlayerEngine::setVarTrue(NonLinearBook* book, const std::string& varId) {
    if (varId.empty() || !book) return;
    Variable* v = book->getVariableById(varId);
    if (v && !v->isDeleted() && !v->getName().empty()) {
        m_context->setVar(v->getName(), true);
    }
}

void PlayerEngine::followLink(const PlayerLink& link, bool fromPageContext) {
    Page* page = m_page;
    // Счётчик переходов (COUNTGET, бит 8 — walk_count в INSTEAD, counters.lua: game.onwalk).
    // Щелчок по ссылке — walk в комнату ссылки: он засчитывается сразу, ещё до модификаций
    // ссылки, поэтому и запрещённый переход (RETURN в ссылке) тратит действие. Технические
    // переходы не считаются (nlb.lua вычитает _technical_walk_count): auto-ссылки, autowired-
    // ссылки (LinkLw.isTechnical), GOTO и второй walk — из комнаты ссылки на цель
    if (!fromPageContext && !link.autoFlag
        && link.kind != LinkKind::AutowiredIn && link.kind != LinkKind::AutowiredOut) {
        m_context->countIncrement(PlayerContext::CountWalk);
    }
    // Страница, покинутая по auto-ссылке сразу после показа, без текста — служебная:
    // её заголовок и картинки не показываем (музыку и звуки оставляем — они продолжают играть)
    if (fromPageContext && m_lastRenderStart <= m_events.size()) {
        bool hasContent = false;
        for (size_t i = m_lastRenderStart; i < m_events.size(); ++i) {
            const auto k = m_events[i].kind;
            if (k == Event::Kind::PageText || k == Event::Kind::ObjectText || k == Event::Kind::Text
                || k == Event::Kind::Achievement || k == Event::Kind::Info) {
                hasContent = true;
                break;
            }
        }
        if (!hasContent) {
            std::vector<Event> kept(m_events.begin(), m_events.begin() + m_lastRenderStart);
            for (size_t i = m_lastRenderStart; i < m_events.size(); ++i) {
                const auto k = m_events[i].kind;
                if (k == Event::Kind::Music || k == Event::Kind::Sound || k == Event::Kind::Voice) kept.push_back(m_events[i]);
            }
            m_events.swap(kept);
        }
        m_lastRenderStart = m_events.size() + 1;  // проверка — только один раз для этой страницы
    }
    NonLinearBook* book = m_book;
    // Модификации ссылки; s — страница (auto-ссылка в autos) или комната ссылки (клик)
    if (!link.modifications.empty()) {
        ModificationInterpreter::ExecContext ctx{book, fromPageContext ? page->getId() : link.id, std::nullopt};
        if (!m_interpreter->execute(link.modifications, ctx)) {
            // RETURN в модификациях ссылки: в экспорте это return из enter комнаты ссылки (или из
            // autos) — код перехода дальше не выполняется: ни переменные ссылки, ни nlbwalk.
            // Так делают «запрещённые» переходы: текст причины и остаться на месте
            flushOutput(false);
            m_context->takeGoto();
            return;
        }
    }
    if (!link.autowiredVarId.empty()) {
        Variable* v = book->getVariableById(link.autowiredVarId);
        if (v && !v->getName().empty()) {
            m_context->setVar(v->getName(), link.autowiredValue);
        }
    }
    setVarTrue(book, link.varId);
    if (link.once) {
        m_context->setVar(SpecialVariablesNameHelper::decorateLinkVisitStateVar(link.id), true);
    }
    flushOutput(false);
    // GOTO из модификаций ссылки имеет приоритет над целью ссылки (вложенный nlbwalk)
    const auto gotoTarget = m_context->takeGoto();
    // enter(s, f): f.autowired истинно, только если переход совершает сама autowired-страница
    const bool fromAutowired = fromPageContext && page->isAutowire();
    const int previousTransitions = m_transitions;
    walkTo(gotoTarget ? *gotoTarget : link.target, fromAutowired);
    // A rejected entry leaves the previous page in place. An enter-time GOTO
    // is a separate walk and must not be reported as the link's own destination.
    if (m_linkObserver && !gotoTarget && m_transitions == previousTransitions + 1
        && m_page && m_page != page && m_page->getId() == link.target) {
        const char* moduleChange = "none";
        std::string edge = link.id;
        if (link.kind == LinkKind::Return && book->getParentNLB() == m_book) {
            moduleChange = "pop";
            if (!page->isUseMPL()) edge = "return:" + page->getId();
        } else if (link.kind == LinkKind::Traverse && m_book->getParentNLB() == book) {
            moduleChange = "push";
            edge = "enter:" + page->getId();
        }
        m_linkObserver(edge, page->getId(), m_page->getId(), fromPageContext && link.autoFlag,
                       moduleChange);
    }
    // Вложенный GOTO в enterPage тоже может привести на исходную цель.
    if (m_autoTraverseObserver && fromPageContext && link.autoFlag && link.kind == LinkKind::Traverse
        && !gotoTarget && m_transitions == previousTransitions + 1
        && m_page && m_page != page && m_page->getId() == link.target) {
        m_autoTraverseObserver(page->getId(), m_page->getId());
    }
}

// ============================================================================ переходы

void PlayerEngine::walkTo(const std::string& pageId, bool fromAutowired) {
    Page* page = m_interpreter->findPage(pageId);
    if (!page) {
        m_events.push_back({Event::Kind::Info, "Страница не найдена: " + pageId});
        return;
    }
    if (++m_transitions > MAX_TRANSITIONS_PER_COMMAND) {
        throw NLBConsistencyException("Too many automatic transitions (endless auto-link loop?) at page " + pageId);
    }
    const Page* previousPage = m_page;
    enterPage(page, fromAutowired);
    // SNAPSHOT пишется в settle() до обновления GameScreen. На новой странице
    // состояние предыдущего экрана уже недействительно.
    if (m_page != previousPage) m_uiState.clear();
}

void PlayerEngine::enterPage(Page* page, bool fromAutowired) {
    rememberPreservedObjects();
    Page* previousPage = m_page;
    NonLinearBook* previousBook = m_book;
    m_page = page;
    m_book = m_interpreter->bookOfPage(page->getId());
    m_context->recordPageVisit(page->getId());
    m_interpreter->resetLastText();

    // STEAD enter(s, f): модификации и переменная страницы, если пришли не из autowired-страницы
    if (!fromAutowired) {
        ModificationInterpreter::ExecContext ctx{m_book, page->getId(), std::nullopt};
        if (!m_interpreter->execute(static_cast<const ModifyingItem*>(page)->getModifications(), ctx)) {
            // RETURN в модификациях страницы — return из enter: остаток enter не выполняется
            // (переменная страницы, initf). Вход отменяет только return false; return без
            // значения (nil) в INSTEAD переход не отменяет
            const auto& value = m_interpreter->lastReturnValue();
            if (value && (*value)->type == cparse::BOOL && !value->asBool()) {
                if (previousPage) {
                    m_context->cancelPageVisit();
                    m_page = previousPage;
                    m_book = previousBook;
                    flushOutput(false);
                    m_context->takeGoto();
                    return;
                }
            }
            if (m_pendingExternalGame) {
                startPendingExternalGame();
                return;
            }
            renderPage();
            return;
        }
        setVarTrue(m_book, page->getVarId());
    }
    // initf(): таймер страницы и звук
    if (!page->getTimerVarId().empty()) {
        if (Variable* timer = m_book->getVariableById(page->getTimerVarId())) {
            if (!timer->getName().empty()) m_context->setVar(timer->getName(), 0);
        }
    }
    m_interpreter->playSound(page->getId());

    // Вызов внешней игры из модификаций страницы — walk(game_room) внутри enter: управление
    // уходит игре сразу, страница покажется, когда игра вернёт ход (повторный вход на неё)
    if (m_pendingExternalGame) {
        startPendingExternalGame();
        return;
    }
    // GOTO из модификаций страницы: walk внутри enter — страница не показывается
    if (auto gotoTarget = m_context->takeGoto()) {
        flushOutput(false);
        walkTo(*gotoTarget, page->isAutowire());
        return;
    }
    renderPage();
}

bool PlayerEngine::runAutos(bool tick) {
    if (!m_page || m_externalGame) {
        return false;
    }
    Page* page = m_page;
    // Таймер (переменная tvarid): обнуляется при входе на страницу (initf) и растёт на 1 за тик.
    // В INSTEAD тик — раз в 200 мс; в пошаговом плеере — ход игрока на странице, команда w
    // или автоматическое ожидание. Переход на новую страницу тиком не считается
    if (tick && !page->getTimerVarId().empty()) {
        if (Variable* timer = m_book->getVariableById(page->getTimerVarId())) {
            const std::string& name = timer->getName();
            if (!name.empty()) {
                m_context->setVar(name, m_context->getVar(name).asInt() + 1);
            }
        }
    }
    // update_action_count(): при новых действиях игрока — callback-объекты
    const int64_t diff = m_context->countGet(0);
    if (diff > m_actionCountDiffPrev) {
        for (const auto& [objId, obj] : m_interpreter->objects()) {
            if (obj->isCallback() && m_interpreter->isObjEnabled(objId)) {
                m_interpreter->objActA(objId);
            }
        }
        flushOutput(false);
    }
    m_actionCountDiffPrev = diff;

    // auto-ссылки: первая сработавшая выполняется, остальные — нет (return false в STEAD)
    for (const PlayerLink& link : buildLinks()) {
        if (link.autoFlag && isLinkAvailable(link) && (!link.needsAction || hasAction())) {
            followLink(link, true);
            return true;
        }
    }
    return false;
}

bool PlayerEngine::hasTimer() const {
    return m_page && !m_page->getTimerVarId().empty();
}

int PlayerEngine::autoWaitTicks() const {
    if (m_settings.realTime || !hasTimer() || !availableChoices().empty()) {
        return 0;
    }
    const auto links = buildLinks();
    if (std::none_of(links.begin(), links.end(), [](const PlayerLink& l) { return l.autoFlag; })) {
        return 0;
    }
    // Ждать больше нечего — проматываем сколько потребуется (анимация гиперперехода).
    // На странице есть объекты — игрок мог бы щёлкнуть, пока идёт время, поэтому сами
    // проматываем только короткую паузу (ход противника в бою); длинную (заставка) — командой w
    return sceneObjects().empty() ? MAX_TIMER_TICKS : SHORT_WAIT_TICKS;
}

bool PlayerEngine::wait() {
    if (m_externalGame || !m_page) {
        return false;
    }
    m_transitions = 0;
    if (!m_settings.realTime) beginCommand();  // тики реального времени не стирают ответ игроку
    finishAction(true);  // ровно один тик таймера (плюс автоматическое ожидание, если ходов нет)
    return true;
}

bool PlayerEngine::look() {
    if (!m_page) {
        return false;
    }
    beginCommand();  // «осмотреться» — новая команда: прежний ответ стирается, сцена описывается заново
    m_shownImages.clear();
    m_preservedImagesShown.clear();  // «осмотреться» показывает экран целиком
    renderPage();
    return true;
}

namespace {
const char* const SAVE_MAGIC = "NLBNAVIGATOR-SAVE";
const char* const SAVE_VERSION = "1";

std::string nowString() {
    const std::time_t t = std::time(nullptr);
    char buf[32];
    std::strftime(buf, sizeof(buf), "%Y-%m-%d %H:%M", std::localtime(&t));
    return buf;
}
}

bool PlayerEngine::canSave() const {
    return m_page && !m_page->isNoSave();
}

void PlayerEngine::writeSave(std::ostream& out) const {
    // Подпись слота: заголовок страницы, если он показывается игроку, иначе начало текста
    std::string label = m_page->isUseCaption() ? trim(displayText(m_interpreter->expandText(m_page->getCaption()))) : "";
    if (label.empty()) {
        label = trim(displayText(m_interpreter->expandText(m_page->getText())));
        const size_t eol = label.find('\n');
        if (eol != std::string::npos) label = label.substr(0, eol);
        if (label.size() > 80) {
            size_t cut = 80;
            while (cut > 0 && (static_cast<unsigned char>(label[cut]) & 0xC0) == 0x80) --cut;  // не рвать UTF-8
            label = label.substr(0, cut) + "…";
        }
    }
    PlayerContext::writeSaveRecord(out, {SAVE_MAGIC, SAVE_VERSION});
    PlayerContext::writeSaveRecord(out, {"book", m_rootBook->getTitle(), m_rootBook->getStartPoint()});
    PlayerContext::writeSaveRecord(out, {"time", nowString()});
    PlayerContext::writeSaveRecord(out, {"label", label});
    PlayerContext::writeSaveRecord(out, {"page", m_page->getId()});
    PlayerContext::writeSaveRecord(out, {"lasttext", m_interpreter->lastText()});
    PlayerContext::writeSaveRecord(out, {"actionprev", std::to_string(m_actionCountDiffPrev)});
    PlayerContext::writeSaveRecord(out, {"music", m_currentMusic});
    if (m_externalGame) {
        PlayerContext::writeSaveRecord(out, {"external", m_externalGame->name, m_externalGame->returnPageId});
    }
    std::vector<std::string> preserved{"preserved", ""};
    preserved.insert(preserved.end(), m_preservedRoots.begin(), m_preservedRoots.end());
    PlayerContext::writeSaveRecord(out, preserved);
    // Состояние экрана (порция VN и т.п.): отдельные записи `ui`, чтобы старые версии плеера их
    // пропускали, а старые сохранения читались с пустым состоянием экрана.
    for (const auto& [key, value] : m_uiState) {
        PlayerContext::writeSaveRecord(out, {"ui", key, value});
    }
    m_context->saveState(out);
}

bool PlayerEngine::saveGame(const std::string& path, std::string& error) const {
    if (!m_page) {
        error = "игра не начата";
        return false;
    }
    if (!canSave()) {
        error = "здесь сохраняться нельзя";
        return false;
    }
    std::ostringstream out(std::ios::binary);
    writeSave(out);
    // Снимок SNAPSHOT — тоже сохранение игры, целиком в одной записи
    if (!m_snapshot.empty()) {
        PlayerContext::writeSaveRecord(out, {"snapshot", m_snapshot});
    }
    // через файловую систему плеера (на консолях — каталог сохранений платформы); атомарно:
    // во временный файл и переименование — сбой записи не портит прежнее сохранение
    if (!FileUtils::writeFileAtomic(path, out.str())) {
        error = "не удалось записать файл " + path;
        return false;
    }
    return true;
}

PlayerEngine::SaveInfo PlayerEngine::readSaveInfo(const std::string& path) const {
    SaveInfo info;
    std::string data;
    if (!FileUtils::readFile(path, data)) {
        return info;
    }
    std::istringstream in(data, std::ios::binary);
    const auto records = PlayerContext::readSaveRecords(in);
    if (records.empty() || records[0].empty() || records[0][0] != SAVE_MAGIC) {
        return info;
    }
    info.exists = true;
    for (const auto& r : records) {
        if (r.size() >= 3 && r[0] == "book") {
            info.compatible = r[2] == m_rootBook->getStartPoint() && r[1] == m_rootBook->getTitle();
        } else if (r.size() >= 2 && r[0] == "time") {
            info.time = r[1];
        } else if (r.size() >= 2 && r[0] == "label") {
            info.label = r[1];
        } else if (!r.empty() && r[0] == "page") {
            break;
        }
    }
    return info;
}

bool PlayerEngine::loadGame(const std::string& path, std::string& error) {
    std::string data;
    if (!FileUtils::readFile(path, data)) {
        error = "файл сохранения не найден";
        return false;
    }
    std::istringstream in(data, std::ios::binary);
    const auto records = PlayerContext::readSaveRecords(in);
    if (records.empty() || records[0].size() < 2 || records[0][0] != SAVE_MAGIC) {
        error = "это не файл сохранения NLBNavigator";
        return false;
    }
    if (records[0][1] != SAVE_VERSION) {
        error = "неподдерживаемая версия сохранения: " + records[0][1];
        return false;
    }
    std::string pageId, snapshot;
    for (const auto& r : records) {
        if (r.size() >= 3 && r[0] == "book"
            && (r[2] != m_rootBook->getStartPoint() || r[1] != m_rootBook->getTitle())) {
            error = "сохранение сделано для другой книги («" + r[1] + "»)";
            return false;
        }
        if (r.size() >= 2 && r[0] == "page") pageId = r[1];
        if (r.size() >= 2 && r[0] == "snapshot") snapshot = r[1];
    }
    if (!m_interpreter->findPage(pageId)) {
        error = "в книге нет страницы из сохранения (" + pageId + ")";
        return false;
    }
    applySave(records);
    m_snapshot = snapshot;
    return true;
}

void PlayerEngine::applySave(const std::vector<std::vector<std::string>>& records) {
    std::string pageId, lastText, music;
    std::optional<ExternalGame> external;
    std::vector<std::string> preservedRoots;
    int64_t actionPrev = 0;
    m_uiState.clear();
    for (const auto& r : records) {
        if (r.size() >= 2 && r[0] == "page") pageId = r[1];
        if (r.size() >= 2 && r[0] == "lasttext") lastText = r[1];
        if (r.size() >= 2 && r[0] == "music") music = r[1];
        if (r.size() >= 3 && r[0] == "ui") m_uiState[r[1]] = r[2];
        if (r.size() >= 3 && r[0] == "external") external = ExternalGame{r[1], r[2]};
        if (!r.empty() && r[0] == "preserved") preservedRoots.assign(r.size() > 2 ? r.begin() + 2 : r.end(), r.end());
        if (r.size() >= 2 && r[0] == "actionprev") {
            try { actionPrev = std::stoll(r[1]); } catch (...) {}
        }
    }
    Page* page = m_interpreter->findPage(pageId);
    const std::string musicBefore = m_currentMusic;
    // Состояние мира целиком из сохранения; страница — без повторного исполнения её модификаций
    m_context->loadState(records);
    m_events.clear();
    m_page = page;
    m_book = m_interpreter->bookOfPage(pageId);
    m_actionCountDiffPrev = actionPrev;
    m_transitions = 0;
    m_interpreter->resetLastText();
    m_interpreter->setLastText(lastText);
    m_shownImages.clear();
    // Музыка, звучавшая в момент сохранения (INSTEAD тоже восстанавливает её при загрузке)
    m_currentMusic = music;
    m_preservedRoots = preservedRoots;
    m_preservedImagesShown.clear();  // после загрузки экран рисуется заново
    // Музыка — как в сохранении (снимке): в том числе тишина, если тогда ничего не играло,
    // а сейчас играет (иначе после «ещё раз» к титулу продолжалась бы музыка финала)
    if (!music.empty() || !musicBefore.empty()) {
        m_events.push_back({Event::Kind::Music, music});
    }
    renderPage();
    // Сохранено во время внешней игры — продолжаем её
    m_externalGame = external;
    m_pendingExternalGame.reset();
    if (m_externalGame) {
        m_events.push_back({Event::Kind::ExternalGame, m_externalGame->name});
    } else if (isFinished()) {
        m_events.push_back({Event::Kind::Finish, ""});
    }
}

void PlayerEngine::tryAgain() {
    if (m_snapshot.empty()) {
        restart();
        return;
    }
    // restore_snapshot в INSTEAD — это загрузка игры, сохранённой в момент SNAPSHOT
    const std::string snapshot = m_snapshot;
    std::istringstream in(snapshot);
    applySave(PlayerContext::readSaveRecords(in));
    m_snapshot = snapshot;
}

void PlayerEngine::finishAction(bool playerTurn) {
    const int renders = m_renderCount;
    settle(playerTurn);
    if (m_renderCount == renders) {
        refreshSceneImages();
    }
}

std::string PlayerEngine::imageKey(const PlayerContext::OutputItem& image) {
    return std::to_string(static_cast<int>(image.kind)) + "|" + image.text + "|" + std::to_string(image.frames);
}

void PlayerEngine::emitObjectImage(const std::string& instanceId, const PlayerContext::OutputItem& image) {
    const Event::Kind kind = image.kind == PlayerContext::OutputKind::Animation ? Event::Kind::Animation : Event::Kind::Image;
    // Поля по порядку: kind, text, frames, id (только у достижений), subject, position
    m_events.push_back({kind, image.text, image.frames, std::string(), sceneLabel(instanceId), objPosition(instanceId)});
    m_shownImages[instanceId] = imageKey(image);
    m_preservedImagesShown[instanceId] = imageKey(image);
}

void PlayerEngine::refreshSceneImages() {
    if (!m_page || m_rootBook->isSuppressMedia()) {
        return;
    }
    // Картинка страницы (выбор по тегу мог измениться)
    if (auto image = m_interpreter->selectImage(m_page->getId())) {
        const std::string key = imageKey(*image);
        if (m_shownImages[m_page->getId()] != key) {
            const Event::Kind kind = image->kind == PlayerContext::OutputKind::Animation ? Event::Kind::Animation : Event::Kind::Image;
            m_events.push_back({kind, image->text, image->frames, ""});
            m_shownImages[m_page->getId()] = key;
        }
    }
    for (const auto& instanceId : sceneObjects()) {
        const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
        if (!obj || !obj->isImageInScene() || m_context->isCollapsed(instanceId)) {
            continue;
        }
        if (auto image = m_interpreter->selectImage(instanceId)) {
            auto shown = m_shownImages.find(instanceId);
            if (shown == m_shownImages.end() || shown->second != imageKey(*image)) {
                emitObjectImage(instanceId, *image);
            }
        }
    }
}

void PlayerEngine::settle(bool playerTurn) {
    // В INSTEAD таймер тикает сам (обычно раз в 200 мс). Если выбирать на странице нечего,
    // а auto-ссылки ждут таймера, время "проматывается" (см. autoWaitTicks)
    const Page* page = m_page;
    bool tick = playerTurn;
    for (int ticks = 0; ; ) {
        // Первый вызов — с тиком (если он положен), после перехода — без: у новой страницы таймер 0
        if (runAutos(tick)) {
            while (runAutos(false)) {
            }
        }
        if (m_page != page) {
            page = m_page;
            ticks = 0;
        }
        if (m_externalGame || ++ticks > autoWaitTicks()) {
            break;
        }
        tick = true;  // следующая итерация — прошёл ещё один тик
    }
    startPendingExternalGame();
    // make_snapshot в INSTEAD: снимок — в конце хода, когда игра уже пришла в покой
    if (m_context->takeSnapshotRequest()) {
        std::ostringstream out;
        writeSave(out);
        m_snapshot = out.str();
    }
    if (!m_externalGame && isFinished()) {
        m_events.push_back({Event::Kind::Finish, ""});
    }
}

void PlayerEngine::setExternalGameFilter(std::function<bool(const std::string&)> isExternalGame) {
    m_isExternalGame = std::move(isExternalGame);
}

void PlayerEngine::startPendingExternalGame() {
    if (!m_pendingExternalGame || !m_page) {
        return;
    }
    m_externalGame = ExternalGame{*m_pendingExternalGame, m_page->getId()};
    m_pendingExternalGame.reset();
    m_events.push_back({Event::Kind::ExternalGame, m_externalGame->name});
}

bool PlayerEngine::finishExternalGame() {
    if (!m_externalGame) {
        return false;
    }
    const std::string returnTo = m_externalGame->returnPageId;
    m_externalGame.reset();
    m_transitions = 0;
    walkTo(returnTo, false);
    settle(false);
    return true;
}

cparse::packToken PlayerEngine::getVariable(const std::string& name) const {
    return m_context->getVar(name);
}

void PlayerEngine::setVariable(const std::string& name, const cparse::packToken& value) {
    m_context->setVar(name, value);
}

bool PlayerEngine::hasVariable(const std::string& name) const {
    return m_context->hasVar(name);
}

std::vector<std::string> PlayerEngine::variableNames() const {
    std::vector<std::string> names;
    for (const auto& [name, value] : m_context->scope().map()) {
        if (name != "true" && name != "false") names.push_back(name);
    }
    return names;  // map уже отсортирован
}

std::vector<std::pair<std::string, std::string>> PlayerEngine::inventoryItems() const {
    std::vector<std::pair<std::string, std::string>> items;
    for (const auto& instanceId : m_context->inventory()) {
        const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
        items.emplace_back(instanceId, obj ? obj->getName() : std::string());
    }
    return items;
}

bool PlayerEngine::giveItem(const std::string& objName) {
    const std::string id = m_interpreter->objIdByName(objName);
    if (id.empty()) return false;
    m_context->inventoryAdd(id);
    return true;
}

bool PlayerEngine::takeItem(const std::string& objName) {
    const std::string id = m_interpreter->objIdByName(objName);
    if (id.empty() || !m_context->inInventory(id)) return false;
    m_context->inventoryRemove(id);
    return true;
}

cparse::packToken PlayerEngine::evaluate(const std::string& expression) const {
    return m_interpreter->evaluate(expression);
}

// ============================================================================ отображение

void PlayerEngine::renderPage() {
    Page* page = m_page;
    ++m_renderCount;
    m_shownImages.clear();
    m_lastRenderStart = m_events.size();
    // s:pic() — выбор картинки по тегу страницы; звук страницы уже выдан в enterPage
    std::vector<PlayerContext::OutputItem> output = m_context->takeOutput();
    if (!m_rootBook->isSuppressMedia()) {
        if (auto image = m_interpreter->selectImage(page->getId())) {
            output.insert(output.begin(), *image);
            m_shownImages[page->getId()] = imageKey(*image);
        }
    }
    // Картинки и звуки — перед текстом страницы
    appendMediaEvents(output);
    // Картинки объектов на странице (imageInScene), после картинки страницы
    const std::vector<std::string> visible = sceneObjects();
    // preserved-объект, исчезнувший с экрана, при следующем появлении показывается заново
    for (auto it = m_preservedImagesShown.begin(); it != m_preservedImagesShown.end();) {
        const bool onScreen = std::find(visible.begin(), visible.end(), it->first) != visible.end()
                              && !m_context->isCollapsed(it->first);
        it = onScreen ? std::next(it) : m_preservedImagesShown.erase(it);
    }
    for (const auto& instanceId : visible) {
        const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
        if (!obj || !obj->isImageInScene() || m_context->isCollapsed(instanceId)) {
            continue;
        }
        if (auto image = m_interpreter->selectImage(instanceId)) {
            if (obj->isPreserved()) {
                auto shown = m_preservedImagesShown.find(instanceId);
                if (shown != m_preservedImagesShown.end() && shown->second == imageKey(*image)) {
                    m_shownImages[instanceId] = shown->second;  // уже на экране с прошлой страницы
                    continue;
                }
            }
            emitObjectImage(instanceId, *image);
        }
    }
    const bool vn = isVnPage(page);
    // VN: заголовок окна — название книги, подпись страницы не показывается
    if (!vn && page->isUseCaption() && !page->getCaption().empty()) {
        const std::string caption = displayText(m_interpreter->expandText(page->getCaption()));
        if (!trim(caption).empty()) m_events.push_back({Event::Kind::PageCaption, caption});
    }
    const std::string text = displayText(m_interpreter->expandText(page->getText()));
    if (!text.empty()) {
        m_events.push_back({Event::Kind::PageText, text});
    }
    // Описания объектов (dsc): неграфические и без suppress_dsc. В VN-экспорте комната
    // не содержит объектов (generateObjsCollection пуст) и альтернативных текстов ссылок
    // decorateObjText: dsc печатает dscf (у графических объектов — возвращает его), кроме suppress_dsc
    for (const auto& instanceId : visible) {
        if (vn) break;
        const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
        if (!obj || obj->isSuppressDsc()) {
            continue;
        }
        // {метка} -> [метка]; пустая метка — щёлкают по картинке, она уже выведена отдельно
        const std::string dsc = displayText(replaceInteractionMarks(m_interpreter->objDscF(instanceId)));
        if (!trim(dsc).empty()) m_events.push_back({Event::Kind::ObjectText, dsc});
    }
    // xdsc: альтернативные тексты недоступных ссылок
    for (const PlayerLink& link : buildLinks()) {
        if (vn) break;
        if (!link.autoFlag && !link.altText.empty() && !isLinkAvailable(link)) {
            m_events.push_back({Event::Kind::AltText, displayText(m_interpreter->expandText(link.altText))});
        }
    }
    // Текст из модификаций страницы, затем достижения — после текста страницы
    m_pageModText.clear();
    ++m_revision;
    for (const auto& item : output) {
        if (item.kind == PlayerContext::OutputKind::Text) {
            const std::string text = displayText(replaceInteractionMarks(item.text));
            if (!trim(text).empty()) {
                m_events.push_back({Event::Kind::Text, text});
                m_pageModText.push_back(sceneText(item.text));
            } else if (isImageOnlyMark(item.text)) {
                m_pageModText.push_back(sceneText(item.text));
            }
        }
        if (item.kind == PlayerContext::OutputKind::Info) {
            m_events.push_back({Event::Kind::Info, item.text});
            captureStyle(item.text);
        }
    }
    for (const auto& item : output) {
        if (item.kind == PlayerContext::OutputKind::Achievement) {
            Event e{Event::Kind::Achievement, item.text};
            const auto colon = item.text.find(": ");  // «Получено достижение: ИМЯ»
            e.id = colon == std::string::npos ? item.text : item.text.substr(colon + 2);
            m_events.push_back(e);
        }
    }
}

void PlayerEngine::flushOutput(bool) {
    std::vector<PlayerContext::OutputItem> output = m_context->takeOutput();
    // Звуки и картинки — первыми, достижения — последними
    appendMediaEvents(output);
    for (const auto& item : output) {
        if (item.kind == PlayerContext::OutputKind::Text) {
            const std::string text = displayText(replaceInteractionMarks(item.text));
            if (!trim(text).empty()) {
                m_events.push_back({Event::Kind::Text, text});
                m_reactionText.push_back(sceneText(item.text));  // для снимка: с {метками}
            } else if (isImageOnlyMark(item.text)) {
                // одна метка без текста ({id|} вывода PDSC) — ссылка-картинка: на экране она есть
                // (значок подсказки карты «Фронтира»), в текстовом выводе — нет
                m_reactionText.push_back(sceneText(item.text));
            }
        }
        if (item.kind == PlayerContext::OutputKind::Info) {
            m_events.push_back({Event::Kind::Info, item.text});
            captureStyle(item.text);
        }
    }
    for (const auto& item : output) {
        if (item.kind == PlayerContext::OutputKind::Achievement) {
            Event e{Event::Kind::Achievement, item.text};
            const auto colon = item.text.find(": ");  // «Получено достижение: ИМЯ»
            e.id = colon == std::string::npos ? item.text : item.text.substr(colon + 2);
            m_events.push_back(e);
        }
    }
}

void PlayerEngine::appendMediaEvents(const std::vector<PlayerContext::OutputItem>& output) {
    using OK = PlayerContext::OutputKind;
    for (const auto& item : output) {
        switch (item.kind) {
            case OK::Image:     m_events.push_back({Event::Kind::Image, item.text}); break;
            case OK::Animation: m_events.push_back({Event::Kind::Animation, item.text, item.frames}); break;
            case OK::Sound:     m_events.push_back({Event::Kind::Sound, item.text}); break;
            case OK::Voice:     m_events.push_back({Event::Kind::Voice, item.text}); break;
            case OK::Music:     m_events.push_back({Event::Kind::Music, item.text}); m_currentMusic = item.text; break;
            default: break;
        }
    }
}

std::string PlayerEngine::objDisp(const std::string& instanceId) const {
    const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
    if (!obj) return instanceId;
    const std::string disp = trim(displayText(m_interpreter->expandText(obj->getDisp())));
    return disp.empty() ? obj->getName() : disp;
}

std::vector<std::string> PlayerEngine::sceneObjects() const {
    std::vector<std::string> result;
    m_sceneDepth.clear();
    if (m_page) {
        collectSceneObjects(m_page->getId(), result, 0);
        // preserved-объекты с прошлых страниц остаются на экране, пока они где-то лежат
        // (REMOVE убирает их) и включены (скрытый свиток вернётся, когда его покажут снова)
        for (const auto& root : m_preservedRoots) {
            if (std::find(result.begin(), result.end(), root) != result.end()
                || m_context->containerOf(root).empty() || !m_interpreter->isObjEnabled(root)) {
                continue;
            }
            result.push_back(root);
            m_sceneDepth[root] = 0;
            if (!m_context->isCollapsed(root)) {
                collectSceneObjects(root, result, 1);
            }
        }
    }
    return result;
}

void PlayerEngine::rememberPreservedObjects() {
    if (!m_page) {
        return;
    }
    // vn.lua: при смене сцены объекты с preserved остаются. Запоминаем видимые корни
    // (объекты, лежащие прямо на странице); вложенные идут вместе с ними
    for (const auto& instanceId : m_context->containerContents(m_page->getId())) {
        const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
        if (obj && obj->isGraphical() && obj->isPreserved()
            && std::find(m_preservedRoots.begin(), m_preservedRoots.end(), instanceId) == m_preservedRoots.end()) {
            m_preservedRoots.push_back(instanceId);
        }
    }
}

void PlayerEngine::collectSceneObjects(const std::string& ownerId, std::vector<std::string>& result,
                                       int depth) const {
    if (depth > 32) return;  // защита от циклической вложенности
    for (const auto& instanceId : m_context->containerContents(ownerId)) {
        if (!m_interpreter->isObjEnabled(instanceId)
            || std::find(result.begin(), result.end(), instanceId) != result.end()) {
            continue;  // выключенный объект скрывает и своё содержимое
        }
        result.push_back(instanceId);
        m_sceneDepth[instanceId] = depth;
        if (!m_context->isCollapsed(instanceId)) {  // у свёрнутого свитка содержимое не видно
            collectSceneObjects(instanceId, result, depth + 1);
        }
    }
}

namespace {
std::vector<std::string> splitLines(const std::string& text);
}

void PlayerEngine::describedObjects(const std::string& ownerId, std::vector<std::string>& result, int depth) const {
    if (depth > 32) return;  // защита от циклической вложенности
    for (const auto& instanceId : m_context->containerContents(ownerId)) {
        if (!m_interpreter->isObjEnabled(instanceId)) continue;  // выключенный скрывает и содержимое
        result.push_back(instanceId);
        if (!m_context->isCollapsed(instanceId)) describedObjects(instanceId, result, depth + 1);
    }
}

std::vector<nlb::presentation::Paragraph> PlayerEngine::objectsText(const std::vector<std::string>& described) const {
    using nlb::presentation::Paragraph;
    using nlb::presentation::TextRun;
    std::vector<Paragraph> result;
    bool started = false;
    for (const auto& instanceId : described) {
        const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
        if (!obj || obj->isSuppressDsc()) continue;
        // без displayText: она срезает хвостовые переводы строк, а «^» в конце описания — перевод
        // строки (у рук в бою «Фронтира» описание — один «^»); экспорт и переводы строк текста
        // книги выводит как «^»
        std::string dsc = m_interpreter->objDscF(instanceId);
        std::replace(dsc.begin(), dsc.end(), '^', '\n');
        if (dsc.empty()) continue;
        if (!started) result.emplace_back();
        else result.back().runs.push_back({TextRun::Kind::Plain, " ", ""});
        started = true;
        bool first = true;
        for (const auto& line : splitLines(dsc)) {
            if (!first) result.emplace_back();
            first = false;
            for (auto& r : textRuns(line, instanceId)) result.back().runs.push_back(std::move(r));
        }
    }
    const auto blank = [](const TextRun& r) {
        return r.kind == TextRun::Kind::Plain && r.text.find_first_not_of(" \t") == std::string::npos;
    };
    for (auto& p : result) {
        auto& runs = p.runs;
        while (!runs.empty() && blank(runs.front())) runs.erase(runs.begin());
        while (!runs.empty() && blank(runs.back())) runs.pop_back();
        if (!runs.empty() && runs.front().kind == TextRun::Kind::Plain) {
            runs.front().text.erase(0, runs.front().text.find_first_not_of(" \t"));
        }
        if (!runs.empty() && runs.back().kind == TextRun::Kind::Plain) {
            runs.back().text.erase(runs.back().text.find_last_not_of(" \t") + 1);
        }
    }
    // перевод строки в конце последнего описания остаётся пустым абзацем: за описаниями в сцене
    // STEAD идёт xdsc экспорта («^» и ссылки после текста) — между описаниями и «Далее» тогда
    // пустая строка («Фронтир»: «Экипировка флота»). В конце сцены пустые абзацы не видны —
    // GameScreen их отбрасывает, как INSTEAD
    return result;
}

std::vector<std::string> PlayerEngine::inventoryObjects() const {
    std::vector<std::string> result;
    for (const auto& instanceId : m_context->inventory()) {
        if (!m_interpreter->isObjEnabled(instanceId)
            || std::find(result.begin(), result.end(), instanceId) != result.end()) {
            continue;
        }
        result.push_back(instanceId);
        collectSceneObjects(instanceId, result, 1);
    }
    return result;
}

bool PlayerEngine::isInInventoryTree(const std::string& instanceId) const {
    const auto objs = inventoryObjects();
    return std::find(objs.begin(), objs.end(), instanceId) != objs.end();
}

bool PlayerEngine::isOnScene(const std::string& instanceId) const {
    const auto objs = sceneObjects();
    return std::find(objs.begin(), objs.end(), instanceId) != objs.end();
}

bool PlayerEngine::hasBehaviour(const Obj* obj) const {
    if (!obj) return false;
    const std::vector<Link*> links = obj->getLinks();  // getLinks() возвращает копию
    return obj->isTakable()
        || !static_cast<const ModifyingItem*>(obj)->getModifications().empty()
        || !obj->getVarId().empty() || !obj->getMorphOverId().empty()
        || !trim(m_interpreter->expandText(obj->getActText())).empty()
        || m_interpreter->commonOf(obj) != nullptr
        || m_interpreter->hasInwardUseLinks(obj->getId())
        || std::any_of(links.begin(), links.end(), [](const Link* l) { return !l->isDeleted(); });
}

std::string PlayerEngine::Placement::toString() const {
    if (!graphical) return "";
    if (!parentId.empty()) {
        return "+" + std::to_string(armX) + "," + std::to_string(armY);  // внутри родителя
    }
    if (!offset.empty()) {
        return origin + "@" + offset;
    }
    return origin + " +" + std::to_string(armX) + "," + std::to_string(armY);
}

PlayerEngine::Placement PlayerEngine::objPlacement(const std::string& instanceId) const {
    Placement p;
    const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
    if (!obj || !obj->isGraphical()) return p;
    p.graphical = true;
    static const char* ORIGINS[] = {"left-top", "middle-top", "right-top", "left-middle", "middle-middle",
                                    "right-middle", "left-bottom", "middle-bottom", "right-bottom"};
    const int origin = static_cast<int>(obj->getCoordsOrigin());
    p.origin = origin >= 0 && origin < 9 ? ORIGINS[origin] : "left-top";
    // decorateObjEffect: у вложенного объекта (контейнер — объект) смещение 0,0 и arm 0,0
    // Объект, положенный в другой объект во время игры (иконка навыка на свитке), тоже
    // раскладывается внутри родителя
    const std::string owner = m_context->containerOf(instanceId);
    const bool runtimeParentObj = !owner.empty() && m_interpreter->findObj(m_context->protoOf(owner)) != nullptr;
    const bool hasParentObj = obj->getContainerType() == Obj::ContainerType::Obj || runtimeParentObj;
    if (hasParentObj) {
        p.parentId = runtimeParentObj ? owner : obj->getContainerId();
        return p;
    }
    if (!obj->getOffset().empty()) {
        p.offset = obj->getOffset();
        return p;
    }
    // ExportManager.getRelativeCoords: координаты относительно страницы, пересчитанные на экран
    // 1920×1080, и getTransformedCoords — отсчёт от выбранного угла
    // на экране книги (файл screen главной книги; по умолчанию 1920×1080) — как
    // ScreenPlacement.arm в NLB; GameScreen переводит в экран 1920×1080 множителем bookScale темы
    const double screenW = m_rootBook->getScreenWidth(), screenH = m_rootBook->getScreenHeight();
    Coords& rel = obj->getRelativeCoords(true);
    const double w = rel.getWidth(), h = rel.getHeight();
    const double left = w != 0 ? std::floor(rel.getLeft() * screenW / w) : 0.0;
    const double top = h != 0 ? std::floor(rel.getTop() * screenH / h) : 0.0;
    double x = left, y = top;
    switch (origin) {
        case 1: x = left - screenW / 2; break;                                 // MiddleTop
        case 2: x = screenW - left; y = 0; break;                              // RightTop (как в экспорте)
        case 3: y = screenH / 2 - top; break;                                  // LeftMiddle
        case 4: x = left - screenW / 2; y = screenH / 2 - top; break;          // MiddleMiddle
        case 5: x = screenW - left; y = screenH / 2 - top; break;              // RightMiddle
        case 6: y = screenH - top; break;                                      // LeftBottom
        case 7: x = left - screenW / 2; y = screenH - top; break;              // MiddleBottom
        case 8: x = screenW - left; y = screenH - top; break;                  // RightBottom
        default: break;                                                        // LeftTop
    }
    p.armX = static_cast<int>(x);
    p.armY = static_cast<int>(y);
    return p;
}

std::string PlayerEngine::objPosition(const std::string& instanceId) const {
    return objPlacement(instanceId).toString();
}

PlayerEngine::ObjKind PlayerEngine::objKind(const Obj* obj) const {
    bool hasLinks = false;
    for (const Link* link : obj->getLinks()) {
        if (!link->isDeleted()) { hasLinks = true; break; }
    }
    if (!obj->isTakable() || hasLinks || m_interpreter->hasInwardUseLinks(obj->getId())) {
        return ObjKind::Obj;
    }
    if (!obj->isGraphical()
        && !obj->getDisps().isEmpty() && obj->getTexts().isEmpty() && obj->getActTexts().isEmpty()
        && obj->getNouseTexts().isEmpty()
        && static_cast<const ModifyingItem*>(obj)->getModifications().empty()
        && obj->getCommonToId().empty()) {
        return ObjKind::Stat;
    }
    return ObjKind::Menu;
}

std::string PlayerEngine::sceneLabel(const std::string& instanceId) const {
    std::string dsc = m_interpreter->objDscF(instanceId);
    size_t open, close;
    if (findInteractionMark(dsc, open, close)) {
        const std::string label = trim(displayText(dsc.substr(open + 1, close - open - 1)));
        if (!label.empty()) return label;
        // {} — щёлкают по картинке; подписью служит текст рядом с ней (первая непустая строка)
        std::istringstream rest(displayText(dsc.substr(0, open) + dsc.substr(close + 1)));
        std::string line;
        while (std::getline(rest, line)) {
            if (!trim(line).empty()) return trim(line);
        }
    }
    const std::string disp = trim(displayText(m_interpreter->expandText(
        m_interpreter->findObj(m_context->protoOf(instanceId)) ? m_interpreter->findObj(m_context->protoOf(instanceId))->getDisp() : "")));
    if (!disp.empty()) return disp;
    // Объект-картинка без подписи (карта в Frontier): подписью служит текст действия
    std::istringstream act(displayText(m_interpreter->objActT(instanceId)));
    std::string line;
    while (std::getline(act, line)) {
        if (!trim(line).empty()) return trim(line);
    }
    return objDisp(instanceId);
}

bool PlayerEngine::isVisibleInInventory(const std::string& instanceId) const {
    const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
    if (!obj) return false;
    if (!trim(m_interpreter->expandText(obj->getDisp())).empty()) return true;
    return !m_rootBook->isSuppressMedia() && !obj->getImageFileName().empty()
           && obj->isImageInInventory() && !obj->isGraphical();
}

std::string PlayerEngine::nouseText(const std::string& instanceId) const {
    const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
    const std::string text = obj ? m_interpreter->expandText(obj->getNouseText()) : "";
    return text.empty() ? m_settings.gameNouseText : text;
}

PlayerEngine::PageView PlayerEngine::view() const {
    PageView v;
    if (!m_page) {
        v.finished = true;
        return v;
    }
    v.pageId = m_page->getId();
    const NonLinearBook* pageBook = m_interpreter->bookOfPage(m_page->getId());
    const bool choiceLinks = pageBook && pageBook->isChoiceLinks();
    for (const PlayerLink& link : availableChoices()) {
        // ExportManager.isInlineLink: в стандартной теме такая ссылка — xact в тексте (xdsc), а не путь.
        // Реплики и «Далее» — всегда выборы, остальное — по виду ссылки, «авто» — по книге
        const bool dialogOrTrivial = link.trivial || (!link.text.empty() && (link.text[0] == '-' || link.text[0] == '"' || link.text[0] == '\''));
        const bool inlineLink = link.display == Link::Kind::Choice || dialogOrTrivial
                                || (link.display == Link::Kind::Auto && choiceLinks);
        v.choices.push_back({displayText(m_interpreter->expandText(link.text)), link.trivial, inlineLink});
    }
    for (const auto& instanceId : sceneObjects()) {
        const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
        // Щёлкнуть можно только по метке {…} в описании или по графическому объекту
        size_t open, close;
        if (obj && (obj->isGraphical() || findInteractionMark(m_interpreter->objDscF(instanceId), open, close))) {
            std::string label = trim(sceneLabel(instanceId));
            const bool active = hasBehaviour(obj);
            if (label.empty()) {
                // Безымянный графический объект без реакции (фон, подложка) — декорация, не показываем
                if (!active) {
                    continue;
                }
                label = obj->getImageFileName().empty() ? instanceId : obj->getImageFileName();
            }
            ObjectView view{instanceId, label, obj->isTakable(), active, objPosition(instanceId)};
            view.placement = objPlacement(instanceId);
            view.collapsed = m_context->isCollapsed(instanceId);
            auto depth = m_sceneDepth.find(instanceId);
            view.depth = depth == m_sceneDepth.end() ? 0 : depth->second;
            v.sceneObjects.push_back(view);
        }
    }
    for (const auto& instanceId : inventoryObjects()) {
        // decorateObjDisp: пустой disp без картинки -> disp = false, предмет в инвентаре не виден
        if (m_interpreter->isObjEnabled(instanceId) && isVisibleInInventory(instanceId)) {
            const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
            // OBJ всегда отвечает (use(s, s) или game.inv); MENU — если щелчок что-то делает; STAT — никогда
            const ObjKind kind = obj ? objKind(obj) : ObjKind::Stat;
            const bool active = kind == ObjKind::Obj || (kind == ObjKind::Menu && hasBehaviour(obj));
            v.inventory.push_back({instanceId, objDisp(instanceId), false, active, objPosition(instanceId)});
        }
    }
    v.finished = isFinished();
    return v;
}

bool PlayerEngine::isFinished() const {
    if (!m_page) {
        return true;
    }
    // VN-экспорт: страница без ссылок — конец игры (theEnd: экран выбора с _try_again),
    // инвентарь и объекты при этом уже недоступны
    if (isVnPage(m_page)) {
        return buildLinks().empty();
    }
    // Есть что выбрать или с чем действовать на странице — игра продолжается
    if (!availableChoices().empty() || !sceneObjects().empty()) {
        return false;
    }
    // Финальная страница книги (Page.isFinish: лист без модуля, не autowired, без возврата):
    // служебные auto-ссылки (карта, настройки по флагам) и предметы инвентаря ход уже не продолжают
    if (m_page->isFinish()) {
        return true;
    }
    // Иначе ходов нет, если нет auto-ссылок, которые могут сработать позже, и инвентарь пуст
    for (const PlayerLink& link : buildLinks()) {
        if (link.autoFlag) {
            return false;
        }
    }
    return m_context->inventory().empty();
}

std::vector<PlayerEngine::Event> PlayerEngine::takeEvents() {
    std::vector<Event> result;
    result.swap(m_events);
    m_lastRenderStart = 1;  // события уже отданы интерфейсу
    // За ход звучит только последняя музыка, как в INSTEAD (set_music только запоминает дорожку,
    // играет она после хода): при цепочке переходов через страницы без текста музыка каждой
    // промежуточной страницы иначе успевала бы запуститься на долю секунды
    const auto last = std::find_if(result.rbegin(), result.rend(),
                                   [](const Event& e) { return e.kind == Event::Kind::Music; });
    if (last != result.rend()) {
        const Event* keep = &*last;
        std::vector<Event> collapsed;
        collapsed.reserve(result.size());
        for (const Event& e : result) {
            if (e.kind != Event::Kind::Music || &e == keep) collapsed.push_back(e);
        }
        result.swap(collapsed);
    }
    return result;
}

// ============================================================================ снимок экрана

namespace {
using namespace nlb::presentation;

Anchor anchorOf(const std::string& origin) {
    static const char* NAMES[] = {"left-top", "middle-top", "right-top", "left-middle", "middle-middle",
                                  "right-middle", "left-bottom", "middle-bottom", "right-bottom"};
    for (int i = 0; i < 9; ++i) if (origin == NAMES[i]) return static_cast<Anchor>(i);
    return Anchor::LeftTop;
}

bool parsePair(const std::string& s, int& x, int& y) {
    const auto comma = s.find(',');
    if (comma == std::string::npos) return false;
    try {
        x = std::stoi(s.substr(0, comma));
        y = std::stoi(s.substr(comma + 1));
        return true;
    } catch (...) {
        return false;
    }
}

AppearEffect effectOf(Obj::Effect e) {
    switch (e) {
        case Obj::Effect::MoveIn: return AppearEffect::MoveIn;
        case Obj::Effect::MoveOut: return AppearEffect::MoveOut;
        case Obj::Effect::FadeIn: return AppearEffect::FadeIn;
        case Obj::Effect::FadeOut: return AppearEffect::FadeOut;
        case Obj::Effect::ZoomIn: return AppearEffect::ZoomIn;
        case Obj::Effect::ZoomOut: return AppearEffect::ZoomOut;
        case Obj::Effect::Overlap: return AppearEffect::Overlap;
        default: return AppearEffect::None;
    }
}

MoveDirection directionOf(Obj::MovementDirection d) {
    switch (d) {
        case Obj::MovementDirection::Left: return MoveDirection::Left;
        case Obj::MovementDirection::Right: return MoveDirection::Right;
        case Obj::MovementDirection::Top: return MoveDirection::Top;
        case Obj::MovementDirection::Bottom: return MoveDirection::Bottom;
        default: return MoveDirection::None;
    }
}

std::vector<std::string> splitLines(const std::string& text) {
    std::vector<std::string> lines;
    std::string cur;
    for (char c : text) {
        if (c == '\n') { lines.push_back(cur); cur.clear(); } else cur += c;
    }
    lines.push_back(cur);
    return lines;
}
}

void PlayerEngine::beginCommand() {
    m_reactionText.clear();
    ++m_revision;
}

void PlayerEngine::captureStyle(const std::string& info) {
    auto value = [&](const char* prefix) -> std::optional<std::string> {
        const std::string p = std::string("[") + prefix + ": ";
        if (info.rfind(p, 0) == 0 && info.size() > p.size()) return info.substr(p.size(), info.size() - p.size() - 1);
        return std::nullopt;
    };
    if (auto v = value("WINGEOM")) m_windowStyle.textGeometry = v;
    if (auto v = value("INVGEOM")) m_windowStyle.inventoryGeometry = v;
    if (auto v = value("WINCOLOR")) m_windowStyle.textColor = v;
    if (auto v = value("INVCOLOR")) m_windowStyle.inventoryColor = v;
}

namespace {
const int ANIMATION_TICK_MS = 40;  // 1000 / nlb._fps
}

int PlayerEngine::timerIntervalMs() const {
    if (!m_page) return 0;
    // STEADExportManager: timer:set(hasFastAnim ? 1 : 200), если у страницы есть таймер или
    // анимация (картинки страницы или объектов) и нет графических объектов — у тех свой цикл vn
    bool animated = m_page->isImageAnimated();
    bool graphical = false;
    for (const auto& id : sceneObjects()) {
        const Obj* obj = m_interpreter->findObj(m_context->protoOf(id));
        if (!obj) continue;
        animated = animated || obj->isAnimatedImage();
        graphical = graphical || obj->isGraphical();
    }
    if (graphical) return hasTimer() ? 200 : 0;
    // Быстрая анимация: timer:set(1), но тик срабатывает, только если с прошлого прошло больше
    // 1000 / nlb._fps мс (_fps = 25) — то есть раз в 40 мс, 25 кадров в секунду
    if (animated) return ANIMATION_TICK_MS;
    return hasTimer() ? 200 : 0;
}

int PlayerEngine::advanceTime(int milliseconds) {
    const int interval = timerIntervalMs();
    if (!m_page || m_externalGame || interval <= 0 || milliseconds <= 0) {
        return 0;
    }
    m_timeAccumulatorMs += milliseconds;
    int ticks = 0;
    // Не больше 1000 тиков за вызов: после долгой паузы (свёрнутое окно) не «догонять» вечно
    while (m_timeAccumulatorMs >= interval && ticks < 1000 && !m_externalGame) {
        m_timeAccumulatorMs -= interval;
        ++ticks;
        ++m_animationTicks;
        const Page* before = m_page;
        wait();
        if (m_page != before) {
            m_timeAccumulatorMs = 0;  // новая страница — её таймер начинается заново
            m_animationTicks = 0;
            break;
        }
    }
    if (ticks >= 1000) m_timeAccumulatorMs = 0;
    if (ticks > 0) ++m_revision;
    return ticks;
}

nlb::presentation::ImageRef PlayerEngine::imageRefFor(const std::string& itemId, bool animated, bool looped) const {
    nlb::presentation::ImageRef ref;
    auto image = m_interpreter->selectImage(itemId);
    if (!image) return ref;
    if (image->kind == PlayerContext::OutputKind::Animation) {
        ref.framePattern = image->text;
        ref.frameCount = image->frames;
        ref.looped = looped;
        if (ref.frameCount > 0) {
            const int64_t t = m_animationTicks;
            ref.currentFrame = static_cast<int>(looped ? (t % ref.frameCount) : std::min<int64_t>(t, ref.frameCount - 1)) + 1;
        }
    } else {
        ref.file.path = image->text;
    }
    (void)animated;
    return ref;
}

nlb::presentation::ImageRef PlayerEngine::textImage(const std::string& instanceId) const {
    // decorateObjText: {"..s.imgv(s).."метка}; анимация — кадр time % N + 1, по кругу
    const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
    if (!obj || obj->isGraphical() || !obj->isImageInScene() || obj->getImageFileName().empty()
        || m_rootBook->isSuppressMedia() || (m_page && isVnPage(m_page))) {
        return {};
    }
    return imageRefFor(instanceId, obj->isAnimatedImage(), true);
}

std::vector<nlb::presentation::TextRun> PlayerEngine::textRuns(const std::string& text, const std::string& objectId) const {
    // {метка} в описании объекта — ссылка на объект (с картинкой объекта, если она есть: тогда и
    // пустая метка {} — ссылка-картинка); в остальном тексте метки становятся текстом
    std::vector<nlb::presentation::TextRun> runs;
    const nlb::presentation::ImageRef image = objectId.empty() ? nlb::presentation::ImageRef{} : textImage(objectId);
    size_t pos = 0;
    while (pos < text.size()) {
        const size_t open = text.find('{', pos);
        const size_t close = open == std::string::npos ? std::string::npos : text.find('}', open);
        if (open == std::string::npos || close == std::string::npos) {
            runs.push_back({nlb::presentation::TextRun::Kind::Plain, text.substr(pos), ""});
            break;
        }
        if (open > pos) runs.push_back({nlb::presentation::TextRun::Kind::Plain, text.substr(pos, open - pos), ""});
        std::string label = text.substr(open + 1, close - open - 1);
        nlb::presentation::ImageRef runImage = image;
        std::string target = objectId;
        // {id|метка} — вывод PDSC: ссылка на объект id (с его картинкой)
        const size_t bar = label.find('|');
        if (bar != std::string::npos && bar > 0 && m_interpreter->findObj(m_context->protoOf(label.substr(0, bar)))) {
            target = label.substr(0, bar);
            label = label.substr(bar + 1);
            runImage = textImage(target);
        }
        if (!label.empty() || !runImage.empty()) {
            // Метка в тексте ответа или модификаций (PDSCS выводит описания вложенных объектов:
            // «Красная Шапочка может {открыть шкаф}») — ссылка на объект сцены с этой меткой
            if (target.empty()) {
                for (const auto& id : sceneObjects()) {
                    if (trim(sceneLabel(id)) == trim(label)) { target = id; break; }
                }
            }
            runs.push_back({target.empty() ? nlb::presentation::TextRun::Kind::Plain : nlb::presentation::TextRun::Kind::ObjectLink,
                            label, target, runImage});
        }
        pos = close + 1;
    }
    return runs;
}

nlb::presentation::ScreenModel PlayerEngine::screen() const {
    using namespace nlb::presentation;
    nlb::presentation::ScreenModel m;
    m.revision = m_revision;
    if (!m_page) return m;
    const Page* page = m_page;
    const bool vn = isVnPage(page);
    m.layout = vn ? Layout::VisualNovel : Layout::Standard;
    m.pageId = page->getId();
    if (!vn && page->isUseCaption()) m.caption = trim(displayText(m_interpreter->expandText(page->getCaption())));
    if (!vn) {
        // STEADExportManager.decoratePageCaption: nam = заголовок или название модуля
        // (getNonEmptyTitle: у модуля без названия — название родителя; совсем без — «...»)
        m.roomTitle = m.caption;
        // заголовок задан, но из одних пробелов («Фронтир»: страница с роликом — caption " ") —
        // экспорт пишет nam = " " (StringHelper.notEmpty не обрезает), и INSTEAD показывает пустой
        // заголовок, а не название книги
        const bool blankCaption = page->isUseCaption() && m.caption.empty() && !page->getCaption().empty();
        if (blankCaption) m.roomTitle = " ";
        for (const NonLinearBook* b = page->getCurrentNLB(); m.roomTitle.empty() && b; b = b->getParentNLB()) {
            m.roomTitle = trim(b->getTitle());
        }
        if (m.roomTitle.empty()) m.roomTitle = "...";
    }
    if (!m_rootBook->isSuppressMedia()) m.pageImage = imageRefFor(page->getId(), page->isImageAnimated(), true);
    m.imageIsBackground = page->isImageBackground();
    m.forceDsc = m_rootBook->isForceDsc() || m_settings.gameForceDsc;

    auto addParagraphs = [&](std::vector<nlb::presentation::Paragraph>& out, const std::string& text, const std::string& objectId) {
        for (const auto& line : splitLines(text)) {
            nlb::presentation::Paragraph p;
            p.runs = textRuns(line, objectId);
            out.push_back(std::move(p));
        }
    };
    const std::string pageText = displayText(m_interpreter->expandText(page->getText()));
    if (!pageText.empty()) addParagraphs(m.pageText, pageText, "");
    if (!pageText.empty()) addParagraphs(m.roomText, sceneText(m_interpreter->expandText(page->getText())), "");

    const PageView view = this->view();
    const std::vector<std::string> visible = sceneObjects();
    // Описания объектов (как в renderPage): неграфические стандартной темы, без suppress_dsc
    if (!vn) {
        for (const auto& instanceId : visible) {
            const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
            if (!obj || obj->isSuppressDsc()) continue;
            const std::string dsc = displayText(m_interpreter->objDscF(instanceId));
            if (!trim(dsc).empty()) addParagraphs(m.pageText, dsc, instanceId);
        }
        std::vector<std::string> described;
        describedObjects(page->getId(), described, 0);
        m.objectsText = objectsText(described);
    }
    for (const auto& text : m_pageModText) addParagraphs(m.pageText, text, "");
    for (const auto& text : m_pageModText) addParagraphs(m.modText, text, "");
    // Ответ на действие показывается и после перехода на другую страницу (автоссылкой или GOTO):
    // так игрок успевает прочитать результат своего действия (улучшение по сравнению с INSTEAD,
    // где ответ терялся; в VN-INSTEAD пагинатор вообще не выводит ответы). Но ответ, дословно
    // совпадающий с текстом новой страницы, не повторяется («Шапочка»: «Шапочка поставила цветы
    // в вазу. Красиво!» — и ответ на применение, и текст VN-страницы, куда ведёт GOTO)
    std::string reactionWords;
    for (const auto& text : m_reactionText) reactionWords += text + " ";
    const bool reactionIsPageText = !pageText.empty() && plainWords(reactionWords) == plainWords(pageText);
    for (const auto& text : reactionIsPageText ? std::vector<std::string>() : m_reactionText) {
        // следующий ответ продолжает предыдущий через пробел (STEAD: p() — через пробел),
        // а строки внутри одного ответа — каждая с новой строки
        const size_t first = m.reactionText.size();
        addParagraphs(m.reactionText, text, "");
        if (first > 0 && first < m.reactionText.size()) m.reactionText[first].joinPrevious = true;
    }

    // Варианты: доступные и (в стандартной теме) недоступные с альтернативным текстом
    for (size_t i = 0; i < view.choices.size(); ++i) {
        nlb::presentation::Choice c;
        c.index = static_cast<int>(i);
        c.text = view.choices[i].text;
        c.trivial = view.choices[i].trivial;
        c.inlineLink = view.choices[i].inlineLink;
        m.choices.push_back(c);
    }
    if (!vn) {
        for (const PlayerLink& link : buildLinks()) {
            if (!link.autoFlag && !link.altText.empty() && !isLinkAvailable(link)) {
                nlb::presentation::Choice c;
                c.index = -1;
                c.enabled = false;
                c.text = displayText(m_interpreter->expandText(link.text));
                c.altText = displayText(m_interpreter->expandText(link.altText));
                m.choices.push_back(c);
            }
        }
    }

    // Объекты сцены: все, что на экране, в порядке обхода (родитель раньше детей). В отличие
    // от консольного view() сюда входят и безымянные декорации (фоны, подложки подсказок):
    // графическому интерфейсу их нужно нарисовать
    std::set<std::string> listed(visible.begin(), visible.end());
    int z = 0;
    for (const auto& instanceId : visible) {
        const Obj* obj = m_interpreter->findObj(m_context->protoOf(instanceId));
        if (!obj) continue;
        struct { std::string instanceId, disp; bool active, takable, collapsed; } ov{
            instanceId, trim(sceneLabel(instanceId)), hasBehaviour(obj), obj->isTakable(), m_context->isCollapsed(instanceId)};
        nlb::presentation::SceneObject so;
        so.id = ov.instanceId;
        const std::string owner = m_context->containerOf(ov.instanceId);
        if (listed.count(owner)) so.parentId = owner;
        so.label = ov.disp;
        so.graphical = obj->isGraphical();
        if (obj->isImageInScene() && !m_rootBook->isSuppressMedia()) {
            so.image = imageRefFor(ov.instanceId, obj->isAnimatedImage(), obj->isLooped());
        }
        if (const Obj* over = obj->getMorphOverId().empty() ? nullptr : obj->getMorphOverObj()) {
            so.hoverImage = imageRefFor(over->getId(), over->isAnimatedImage(), over->isLooped());
        }
        const auto p = objPlacement(ov.instanceId);
        so.placement.anchor = anchorOf(p.origin);
        if (!p.offset.empty() && parsePair(p.offset, so.placement.offsetX, so.placement.offsetY)) {
            so.placement.hasOffset = true;
        }
        so.placement.armX = p.armX;
        so.placement.armY = p.armY;
        if (!p.parentId.empty() && obj->getContainerType() == Obj::ContainerType::Obj) {
            // iarm (decorateObjArm): только у объекта, вложенного в объект в самой книге — его
            // offset или координаты относительно родителя. Объектам, положенным в контейнер во
            // время игры (иконки навыков на свитке), vn.lua ставит arm = {0, y}: столбиком сверху
            // вниз, каждый ниже предыдущего на его высоту
            so.placement.hasInnerArm = true;
            if (!parsePair(obj->getOffset(), so.placement.innerArmX, so.placement.innerArmY)) {
                Coords& rel = obj->getRelativeCoords(true);
                so.placement.innerArmX = static_cast<int>(rel.getLeft());
                so.placement.innerArmY = static_cast<int>(rel.getTop());
            }
        }
        so.appearance.effect = effectOf(obj->getEffect());
        so.appearance.direction = directionOf(obj->getMovementDirection());
        so.appearance.maxStep = so.image.frameCount > 0 ? so.image.frameCount : obj->getMaxFrame();
        so.appearance.startFrame = obj->getStartFrame();
        so.appearance.curStep = obj->getStartFrame() > 0 ? obj->getStartFrame()
            : (so.appearance.effect == AppearEffect::FadeIn || so.appearance.effect == AppearEffect::FadeOut
               || so.appearance.effect == AppearEffect::None) ? 0 : 2;
        so.appearance.pauseFrames = obj->getPauseFrames();
        so.appearance.preloadFrames = obj->getPreloadFrames();
        so.zOrder = z++;
        so.visible = m_interpreter->isObjEnabled(ov.instanceId);
        so.collapsed = ov.collapsed;
        so.active = ov.active;
        so.takable = ov.takable;
        so.preserved = obj->isPreserved();
        so.showOnCursor = obj->isShowOnCursor();
        so.clearUnderTooltip = obj->isClearUnderTooltip();
        so.actOnKey = obj->isActOnKey();
        so.loadOnce = obj->isLoadOnce();
        so.cacheText = obj->isCacheText();
        so.noRedrawOnAct = obj->isNoRedrawOnAct();
        m.sceneObjects.push_back(std::move(so));
    }
    std::set<std::string> inInventory;
    for (const auto& v : view.inventory) inInventory.insert(v.instanceId);
    for (const auto& iv : view.inventory) {
        const Obj* obj = m_interpreter->findObj(m_context->protoOf(iv.instanceId));
        nlb::presentation::InventoryItem item;
        item.id = iv.instanceId;
        const std::string owner = m_context->containerOf(iv.instanceId);
        if (inInventory.count(owner)) item.parentId = owner;
        item.label = iv.disp;
        item.active = iv.active;
        if (obj && obj->isImageInInventory() && !m_rootBook->isSuppressMedia()) {
            item.icon = imageRefFor(iv.instanceId, obj->isAnimatedImage(), obj->isLooped());
            // disp пуст — в экспорте disp = img(…): в инвентаре только картинка, без имени объекта
            // (имя — подпись для консоли, objDisp)
            if (!item.icon.empty() && trim(displayText(m_interpreter->expandText(obj->getDisp()))).empty()) item.label.clear();
        }
        m.inventory.push_back(std::move(item));
    }
    m.style = m_windowStyle;
    m.timerIntervalMs = timerIntervalMs();
    m.timerActive = m.timerIntervalMs > 0;
    m.finished = view.finished;
    m.canSave = canSave();
    if (m_externalGame) m.externalGame = m_externalGame->name;
    return m;
}
