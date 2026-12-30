#include "SdlPlayer.h"

#include "PlatformFactory.h"
#include "nlb/presentation/Localization.h"

#include <SDL3_image/SDL_image.h>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <utility>
#include <fstream>
#include <iostream>

#include "nlb/audio/SdlAudioBackend.h"
#include "nlb/presentation/BookMediaSource.h"
#include "nlb/presentation/ScreenModelJson.h"
#include "nlb/presentation/Session.h"
#include "nlb/util/BookPack.h"
#include "nlb/util/FileUtils.h"

using namespace nlb::presentation;

namespace {

constexpr char wolvesContainer[] = "f293bb53-86f5-4600-ac29-3b60e8da760e";
constexpr char wolvesEntryPage[] = "e10b657b-d06c-4b34-be66-a7322266755c";

/// Шрифт по умолчанию: свой каталог fonts/, затем системные шрифты с кириллицей
std::string findFont(const std::string& bookPath) {
    std::vector<std::string> candidates;
    const char* base = SDL_GetBasePath();
    if (base) {
        candidates.push_back(std::string(base) + "fonts/DejaVuSans.ttf");
        candidates.push_back(std::string(base) + "fonts/default.ttf");
    }
    candidates.push_back(FileUtils::combinePath(bookPath, "fonts/default.ttf"));
    // шрифт темы из книги или пакета (тема игры, затем базовая) — есть почти у всякой книги с темой
    for (const char* theme : {"__theme__", "__base_theme__"}) {
        for (const char* font : {"fonts/sans.ttf", "sans.ttf"}) {
            candidates.push_back(FileUtils::combinePath(FileUtils::combinePath(bookPath, theme), font));
        }
    }
#ifdef __ANDROID__
    // системные шрифты Android (с кириллицей)
    candidates.push_back("/system/fonts/Roboto-Regular.ttf");
    candidates.push_back("/system/fonts/NotoSans-Regular.ttf");
    candidates.push_back("/system/fonts/DroidSans.ttf");
#endif
#ifdef _WIN32
    candidates.push_back("C:/Windows/Fonts/segoeui.ttf");
    candidates.push_back("C:/Windows/Fonts/arial.ttf");
#endif
    candidates.push_back("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf");
    candidates.push_back("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf");
    candidates.push_back("/System/Library/Fonts/Supplemental/Arial.ttf");
    for (const auto& c : candidates) if (FileUtils::exists(c)) return c;
    return "";
}
}

SdlPlayer::SdlPlayer(Options options) : m_options(std::move(options)) {}

void SdlPlayer::fatal(const std::string& message) {
    // в консоль (на Android — в logcat), а на телефоне ещё и окном: консоли там не видно
    std::cerr << message << std::endl;
#ifdef __ANDROID__
    SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, "NLBNavigator", message.c_str(), nullptr);
#endif
}

SdlPlayer::~SdlPlayer() {
    shutdown();
}

bool SdlPlayer::init() {
    if (!SDL_Init(SDL_INIT_VIDEO | SDL_INIT_EVENTS | SDL_INIT_GAMEPAD)) {
        fatal(std::string("SDL_Init: ") + SDL_GetError());
        return false;
    }
    if (!TTF_Init()) {
        fatal(std::string("TTF_Init: ") + SDL_GetError());
        return false;
    }
    m_fontPath = m_options.fontPath.empty() ? findFont(m_options.bookPath) : m_options.fontPath;
    if (m_fontPath.empty()) {
        fatal("Нет шрифта: укажите --font <файл .ttf>");
        return false;
    }
    m_media = std::make_unique<BookMediaSource>(m_options.bookPath);
    if (m_options.sound) {
        m_audio = std::make_unique<nlb::audio::SdlAudioBackend>(*m_media);
        if (!m_audio->isAvailable()) {
            std::cerr << "Warning: sound is not available: " << m_audio->lastError() << std::endl;
            m_audio.reset();
        }
    }
    m_session = std::make_unique<Session>(m_audio.get());
    Session::Options so;
    so.bookPath = m_options.bookPath;
    so.exportMode = m_options.exportMode;
    so.achievementsPath = m_options.achievementsPath;
    so.savesDir = m_options.savesDir;
    if (m_options.deterministicStart >= 0) {
        so.deterministic = true;
        so.deterministicStart = m_options.deterministicStart;
    }
    // язык: ключ запуска (--lang, -epiclocale от Epic Games Launcher…), затем языки системы
    {
        const std::string fromArgs = nlb::presentation::languageFromArgs(m_options.args);
        if (!fromArgs.empty()) so.preferredLanguages.push_back(fromArgs);
        int count = 0;
        if (SDL_Locale** locales = SDL_GetPreferredLocales(&count)) {
            for (int i = 0; i < count; ++i) if (locales[i] && locales[i]->language) so.preferredLanguages.push_back(locales[i]->language);
            SDL_free(locales);
        }
    }
    std::string error;
    if (!m_session->open(so, error)) {
        fatal("Не удалось открыть книгу: " + error);
        return false;
    }
    // Игровые площадки: достижения, статистика и рекорды книги — в Steam, Epic и т. д.
    if (!m_options.platforms.empty()) {
        const std::string configPath = !m_options.platformConfig.empty() ? m_options.platformConfig : m_session->platformConfigPath();
        nlb::platform::PlatformConfig config = nlb::platform::PlatformConfig::load(configPath);
        auto bridge = std::make_unique<nlb::platform::PlatformBridge>(config);
        for (const auto& name : m_options.platforms) {
            std::string perror;
            auto services = nlb::platform::createPlatformServices(name, config, m_options.args, perror);
            if (!perror.empty()) std::cerr << "Площадка " << name << ": " << perror << std::endl;
            bridge->add(std::move(services));
        }
        std::cerr << "Площадки: настройки " << (configPath.empty() ? "нет (platform.ini)" : configPath) << std::endl;
        m_session->setPlatforms(std::move(bridge));
    }
    if (!m_options.logPath.empty() && !m_session->setLogFile(m_options.logPath, error)) {
        std::cerr << "Warning: " << error << std::endl;
    }
    const std::string title = "NLBNavigator — " + m_session->title();
    if (!SDL_CreateWindowAndRenderer(title.c_str(), m_options.windowWidth, m_options.windowHeight,
                                     SDL_WINDOW_RESIZABLE, &m_window, &m_renderer)) {
        fatal(std::string("SDL_CreateWindowAndRenderer: ") + SDL_GetError());
        return false;
    }
    // Экран темы (часть экрана 1920×1080) вписывается в окно с полями (letterbox) — updateArea
    SDL_SetRenderDrawBlendMode(m_renderer, SDL_BLENDMODE_BLEND);
    SDL_SetRenderVSync(m_renderer, 1);

    GameScreen::Options go;
    go.themeDir = m_options.themeDir;
    go.baseThemeDir = m_options.baseThemeDir;
    go.choicesScreen = m_options.choicesScreen;
    go.textScale = m_options.textScale;
    go.soundAvailable = m_audio != nullptr;
    go.clock = [] { return static_cast<uint64_t>(SDL_GetTicks()); };
    m_transitions = m_options.transitions < 0 ? m_options.scriptPath.empty() : m_options.transitions > 0;
    go.transitions = m_transitions;
    m_screen = std::make_unique<GameScreen>(*m_session, go);
    std::cerr << "Оформление: " << m_screen->describeThemes() << std::endl;
    // Полный экран: пункт меню, F11 и Alt+Enter; экран книги вписывается в него с полями, как в окне
    m_screen->setFullscreenHandler(
        [this](bool on) { SDL_SetWindowFullscreen(m_window, on); },
        [this] { return (SDL_GetWindowFlags(m_window) & SDL_WINDOW_FULLSCREEN) != 0; });
    if (m_options.fullscreen) SDL_SetWindowFullscreen(m_window, true);
    return true;
}

void SdlPlayer::shutdown() {
    for (auto& [k, t] : m_images) if (t) SDL_DestroyTexture(t);
    for (auto& [k, t] : m_texts) if (t) SDL_DestroyTexture(t);
    m_images.clear();
    m_texts.clear();
    if (m_frame) SDL_DestroyTexture(m_frame);
    if (m_snapshot) SDL_DestroyTexture(m_snapshot);
    m_frame = m_snapshot = nullptr;
    m_screen.reset();
    m_session.reset();
    m_audio.reset();
    for (auto& [k, f] : m_fonts) if (f) TTF_CloseFont(f);
    m_fonts.clear();
    if (m_renderer) SDL_DestroyRenderer(m_renderer);
    if (m_window) SDL_DestroyWindow(m_window);
    m_renderer = nullptr;
    m_window = nullptr;
    if (TTF_WasInit()) TTF_Quit();
    SDL_Quit();
}

int SdlPlayer::run() {
    if (!init()) return 1;
    if (!m_options.scriptPath.empty()) {
        return runScript() ? 0 : 2;
    }
    loop();
    return 0;
}

// ============================================================================ цикл и ввод

void SdlPlayer::loop() {
    Uint64 last = SDL_GetTicks();
    while (!m_quit && !m_screen->quitRequested()) {
        SDL_Event e;
        while (SDL_PollEvent(&e)) handleEvent(e);
        const Uint64 now = SDL_GetTicks();
        stickRepeat(now);
        m_screen->update(static_cast<int>(now - last));
        last = now;
        renderFrame();
        SDL_RenderPresent(m_renderer);
        if (SDL_GetWindowFlags(m_window) & SDL_WINDOW_MINIMIZED) SDL_Delay(50);
    }
}

void SdlPlayer::stickRepeat(Uint64 now) {
    using Key = GameScreen::Key;
    if ((m_stickDx == 0 && m_stickDy == 0) || now < m_stickRepeatAt) return;
    m_screen->key(m_stickDy < 0 ? Key::Up : m_stickDy > 0 ? Key::Down : m_stickDx < 0 ? Key::Left : Key::Right);
    m_stickRepeatAt = now + (m_stickRepeatAt == 0 ? 400 : 180);  // первый повтор — позже
}

void SdlPlayer::handleEvent(SDL_Event& e) {
    SDL_ConvertEventToRenderCoordinates(m_renderer, &e);
    // логические координаты окна — от начала экрана темы; GameScreen ждёт координаты 1920×1080
    if (e.type == SDL_EVENT_MOUSE_BUTTON_DOWN || e.type == SDL_EVENT_MOUSE_BUTTON_UP) {
        e.button.x += m_area.x;
        e.button.y += m_area.y;
    } else if (e.type == SDL_EVENT_MOUSE_MOTION) {
        e.motion.x += m_area.x;
        e.motion.y += m_area.y;
    }
    switch (e.type) {
        case SDL_EVENT_QUIT: m_quit = true; break;
        case SDL_EVENT_MOUSE_BUTTON_DOWN:
            if (e.button.button == SDL_BUTTON_LEFT) m_screen->press(e.button.x, e.button.y);
            else m_screen->click(e.button.x, e.button.y, e.button.button == SDL_BUTTON_RIGHT);
            break;
        case SDL_EVENT_MOUSE_BUTTON_UP:
            if (e.button.button == SDL_BUTTON_LEFT) m_screen->release(e.button.x, e.button.y);
            break;
        case SDL_EVENT_MOUSE_MOTION:
            m_screen->mouseMove(e.motion.x, e.motion.y);
            break;
        case SDL_EVENT_MOUSE_WHEEL: {
            // «перевёрнутое» колесо (macOS) — наоборот
            float dy = e.wheel.y;
            if (e.wheel.direction == SDL_MOUSEWHEEL_FLIPPED) dy = -dy;
            m_screen->wheel(dy);
            break;
        }
        case SDL_EVENT_GAMEPAD_ADDED:
            SDL_OpenGamepad(e.gdevice.which);  // геймпад: крестовина/стик — выбор, A — нажать, B — назад
            break;
        case SDL_EVENT_GAMEPAD_BUTTON_DOWN: {
            using Key = GameScreen::Key;
            switch (e.gbutton.button) {
                case SDL_GAMEPAD_BUTTON_DPAD_UP: m_screen->key(Key::Up); break;
                case SDL_GAMEPAD_BUTTON_DPAD_DOWN: m_screen->key(Key::Down); break;
                case SDL_GAMEPAD_BUTTON_DPAD_LEFT: m_screen->key(Key::Left); break;
                case SDL_GAMEPAD_BUTTON_DPAD_RIGHT: m_screen->key(Key::Right); break;
                case SDL_GAMEPAD_BUTTON_SOUTH: m_screen->key(Key::Accept); break;
                case SDL_GAMEPAD_BUTTON_EAST: m_screen->key(Key::Back); break;
                case SDL_GAMEPAD_BUTTON_START: m_screen->key(Key::Escape); break;  // меню
                case SDL_GAMEPAD_BUTTON_LEFT_SHOULDER: m_screen->key(Key::PageUp); break;
                case SDL_GAMEPAD_BUTTON_RIGHT_SHOULDER: m_screen->key(Key::PageDown); break;
                default: break;
            }
            break;
        }
        case SDL_EVENT_GAMEPAD_AXIS_MOTION: {
            // левый стик — как крестовина (с повтором); правый по вертикали — прокрутка текста
            const float v = e.gaxis.value / 32767.0f;
            if (e.gaxis.axis == SDL_GAMEPAD_AXIS_LEFTX || e.gaxis.axis == SDL_GAMEPAD_AXIS_LEFTY) {
                int& d = e.gaxis.axis == SDL_GAMEPAD_AXIS_LEFTX ? m_stickDx : m_stickDy;
                const int nd = v > 0.6f ? 1 : v < -0.6f ? -1 : (std::fabs(v) < 0.3f ? 0 : d);
                if (nd != d) { d = nd; m_stickRepeatAt = 0; }  // новое отклонение — сразу нажатие
            } else if (e.gaxis.axis == SDL_GAMEPAD_AXIS_RIGHTY && std::fabs(v) > 0.6f) {
                m_screen->wheel(v > 0 ? -1 : 1);
            }
            break;
        }
        case SDL_EVENT_KEY_DOWN: {
            const SDL_Keycode k = e.key.key;
            using Key = GameScreen::Key;
            if (k == SDLK_F11 || (k == SDLK_RETURN && (e.key.mod & SDL_KMOD_ALT))) {
                SDL_SetWindowFullscreen(m_window, (SDL_GetWindowFlags(m_window) & SDL_WINDOW_FULLSCREEN) == 0);
            } else if (k == SDLK_ESCAPE || k == SDLK_AC_BACK) m_screen->key(Key::Escape);  // «Назад» Android — как Esc
            else if (k == SDLK_SPACE) m_screen->key(Key::Space);
            else if (k == SDLK_RETURN) m_screen->key(Key::Enter);
            else if (k == SDLK_PAGEUP) m_screen->key(Key::PageUp);
            else if (k == SDLK_PAGEDOWN) m_screen->key(Key::PageDown);
            else if (k == SDLK_F5) m_screen->key(Key::Save);
            else if (k == SDLK_F9) m_screen->key(Key::Load);
            else if (k >= SDLK_1 && k <= SDLK_9) m_screen->key(Key::Digit, static_cast<int>(k - SDLK_1) + 1);
            break;
        }
        default: break;
    }
}

void SdlPlayer::updateArea() {
    // В окно вписывается экран темы текущей страницы, как в INSTEAD (scr.w×scr.h -> окно): поля
    // только с одной стороны. Раньше вписывался весь экран 1920×1080, а в нём тема 4:3 — уже со
    // своими полями, и у «Фронтира» (800×600) в широком окне поля были и по бокам, и сверху-снизу
    m_area = m_screen->screenArea();
    const int lw = std::max(1, static_cast<int>(std::lround(m_area.w)));
    const int lh = std::max(1, static_cast<int>(std::lround(m_area.h)));
    if (lw != m_logicalW || lh != m_logicalH) {
        m_logicalW = lw;
        m_logicalH = lh;
        SDL_SetRenderLogicalPresentation(m_renderer, lw, lh, SDL_LOGICAL_PRESENTATION_LETTERBOX);
    }
}

void SdlPlayer::renderFrame() {
    updateArea();
    // Масштаб окна: текст, как в INSTEAD, рисуется шрифтом размера font_size × scale (целое),
    // а не растягивается из 1920×1080 — тогда переносы и межстрочные расстояния те же
    int ow = 0, oh = 0;
    if (SDL_GetCurrentRenderOutputSize(m_renderer, &ow, &oh) && ow > 0 && oh > 0) {
        m_pixelScale = std::min(ow / m_area.w, oh / m_area.h);
    }
    // поля окна — цветом рамки темы (scr.col.brd), как вокруг экрана темы внутри 1920×1080
    const nlb::presentation::Color border = m_screen->borderColor();
    SDL_SetRenderDrawColor(m_renderer, border.r, border.g, border.b, 255);
    SDL_RenderClear(m_renderer);
    if (!m_transitions) {
        m_screen->render(*this);
        return;
    }
    // Кадр — в текстуру размером с область экрана 1920×1080 в окне (в пикселях окна, текст по-прежнему
    // 1:1), с той же логической раскладкой; затем — в окно. Прежний кадр остаётся в текстуре до
    // следующего, и перед переходом его можно сохранить
    SDL_FRect area{};
    SDL_GetRenderLogicalPresentationRect(m_renderer, &area);
    ensureFrameTextures(std::max(1, static_cast<int>(std::lround(area.w))), std::max(1, static_cast<int>(std::lround(area.h))));
    if (!m_frame) {
        m_screen->render(*this);
        return;
    }
    if (m_screen->needsSnapshot()) {
        m_snapshotValid = false;
        if (m_frameValid && m_snapshot && SDL_SetRenderTarget(m_renderer, m_snapshot)) {
            SDL_SetTextureBlendMode(m_frame, SDL_BLENDMODE_NONE);
            SDL_RenderTexture(m_renderer, m_frame, nullptr, nullptr);
            m_snapshotValid = true;
        }
    }
    SDL_SetRenderTarget(m_renderer, m_frame);
    SDL_SetRenderDrawColor(m_renderer, border.r, border.g, border.b, 255);
    SDL_RenderClear(m_renderer);
    m_screen->render(*this);
    SDL_SetRenderTarget(m_renderer, nullptr);
    SDL_SetTextureBlendMode(m_frame, SDL_BLENDMODE_NONE);
    const SDL_FRect full{0, 0, static_cast<float>(m_logicalW), static_cast<float>(m_logicalH)};
    SDL_RenderTexture(m_renderer, m_frame, nullptr, &full);
    m_frameValid = true;
}

void SdlPlayer::ensureFrameTextures(int w, int h) {
    float tw = 0, th = 0;
    if (m_frame && SDL_GetTextureSize(m_frame, &tw, &th) && static_cast<int>(tw) == w && static_cast<int>(th) == h
        && m_frameLogicalW == m_logicalW && m_frameLogicalH == m_logicalH) return;
    m_frameLogicalW = m_logicalW;
    m_frameLogicalH = m_logicalH;
    if (m_frame) SDL_DestroyTexture(m_frame);
    if (m_snapshot) SDL_DestroyTexture(m_snapshot);
    m_frameValid = m_snapshotValid = false;
    m_frame = SDL_CreateTexture(m_renderer, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_TARGET, w, h);
    m_snapshot = SDL_CreateTexture(m_renderer, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_TARGET, w, h);
    for (SDL_Texture* t : {m_frame, m_snapshot}) {
        if (!t) continue;
        SDL_SetTextureScaleMode(t, SDL_SCALEMODE_NEAREST);  // размер тот же — копия 1:1
        // у каждой цели своя логическая раскладка: экран темы, как у окна
        SDL_SetRenderTarget(m_renderer, t);
        SDL_SetRenderLogicalPresentation(m_renderer, m_logicalW, m_logicalH, SDL_LOGICAL_PRESENTATION_LETTERBOX);
    }
    // копия кадра в m_snapshot — пиксель в пиксель, без логической раскладки
    if (m_snapshot) {
        SDL_SetRenderTarget(m_renderer, m_snapshot);
        SDL_SetRenderLogicalPresentation(m_renderer, 0, 0, SDL_LOGICAL_PRESENTATION_DISABLED);
    }
    SDL_SetRenderTarget(m_renderer, nullptr);
}

void SdlPlayer::drawSnapshot(float alpha) {
    if (!m_snapshotValid || !m_snapshot) return;
    SDL_SetTextureBlendMode(m_snapshot, SDL_BLENDMODE_BLEND);
    SDL_SetTextureAlphaModFloat(m_snapshot, alpha);
    const SDL_FRect full{0, 0, static_cast<float>(m_logicalW), static_cast<float>(m_logicalH)};
    SDL_RenderTexture(m_renderer, m_snapshot, nullptr, &full);
    SDL_SetTextureAlphaModFloat(m_snapshot, 1.0f);
}

// ============================================================================ рендерер

TTF_Font* SdlPlayer::openFont(const std::string& path, float size) {
    std::string rel;
    if (!BookPack::resolve(path, rel)) return TTF_OpenFont(path.c_str(), size);
    // шрифт темы, зашитой в пакет: SDL_ttf читает его из памяти, пока шрифт открыт
    auto& data = m_fontData[path];
    if (!data) {
        data = std::make_shared<std::string>();
        if (!FileUtils::readFile(path, *data)) return nullptr;
    }
    SDL_IOStream* io = SDL_IOFromConstMem(data->data(), data->size());
    return io ? TTF_OpenFontIO(io, true, size) : nullptr;
}

TTF_Font* SdlPlayer::font(const FontRef& ref) {
    const std::string file = (!ref.file.empty() && FileUtils::exists(ref.file)) ? ref.file : m_fontPath;
    const float size = std::floor(ref.size * m_pixelScale);  // как font_size * scale в INSTEAD (int)
    const std::string key = file + "|" + std::to_string(size);
    auto it = m_fonts.find(key);
    if (it != m_fonts.end()) return it->second;
    TTF_Font* f = openFont(file, size);
    if (!f && file != m_fontPath) f = TTF_OpenFont(m_fontPath.c_str(), size);
    // Лёгкий хинтинг, как у INSTEAD по умолчанию (fnt_load: hinting_sw = 1 -> TTF_HINTING_LIGHT):
    // с обычным хинтингом ширины глифов и пробела округляются вверх, строка выходит шире на 1–3 %,
    // и переносы расходятся с INSTEAD (wolfman: «светила» уходило на вторую строку). Задаётся до
    // первого измерения: смена хинтинга у шрифта с уже загруженными глифами на размеры не влияет
    if (f) TTF_SetFontHinting(f, TTF_HINTING_LIGHT);
    m_fonts[key] = f;
    return f;
}

SDL_Texture* SdlPlayer::textTexture(const std::string& text, TTF_Font* f, SDL_Color color) {
    if (text.empty() || !f) return nullptr;
    const std::string key = std::to_string(reinterpret_cast<uintptr_t>(f)) + "|" + std::to_string(color.r) + ","
        + std::to_string(color.g) + "," + std::to_string(color.b) + "|" + text;
    auto it = m_texts.find(key);
    if (it != m_texts.end()) return it->second;
    if (m_texts.size() > 4000) {  // кэш надписей не растёт бесконечно
        for (auto& [k, t] : m_texts) SDL_DestroyTexture(t);
        m_texts.clear();
    }
    SDL_Surface* surface = TTF_RenderText_Blended(f, text.c_str(), 0, color);
    SDL_Texture* tex = surface ? SDL_CreateTextureFromSurface(m_renderer, surface) : nullptr;
    if (surface) SDL_DestroySurface(surface);
    m_texts[key] = tex;
    return tex;
}

SDL_Texture* SdlPlayer::textureFor(const std::string& path) {
    if (path.empty()) return nullptr;
    auto it = m_images.find(path);
    if (it != m_images.end()) return it->second;
    SDL_Texture* tex = nullptr;
    // Полный путь (картинки темы: фон, рамки) — напрямую, с диска или из пакета; иначе — медиа книги
    std::string rel;
    const bool fullPath = path.find_first_of("/\\") != std::string::npos && FileUtils::exists(path) && !FileUtils::isDirectory(path);
    const std::string file = fullPath ? (BookPack::resolve(path, rel) ? std::string() : path) : m_media->filePath(MediaRef{path});
    if (fullPath && file.empty()) {
        std::string direct;
        if (FileUtils::readFile(path, direct) && !direct.empty()) {
            SDL_IOStream* io = SDL_IOFromConstMem(direct.data(), direct.size());
            if (io) tex = IMG_LoadTexture_IO(m_renderer, io, true);
        }
    } else if (!file.empty()) {
        tex = IMG_LoadTexture(m_renderer, file.c_str());
    } else {
        std::vector<uint8_t> bytes;
        if (m_media->read(MediaRef{path}, bytes) && !bytes.empty()) {
            SDL_IOStream* io = SDL_IOFromConstMem(bytes.data(), bytes.size());
            if (io) tex = IMG_LoadTexture_IO(m_renderer, io, true);
        }
    }
    if (m_images.size() > 600) {  // анимации из сотен кадров: держим в памяти не всё
        for (auto& [k, t] : m_images) if (t) SDL_DestroyTexture(t);
        m_images.clear();
    }
    m_images[path] = tex;  // в том числе nullptr: отсутствующий файл не ищем каждый кадр
    return tex;
}

bool SdlPlayer::imageSize(const std::string& path, float& w, float& h) {
    SDL_Texture* tex = textureFor(path);
    if (!tex) return false;
    SDL_GetTextureSize(tex, &w, &h);
    return true;
}

void SdlPlayer::drawImage(const std::string& path, const RectF& dst, float alpha) {
    SDL_Texture* tex = textureFor(path);
    if (!tex) return;
    const SDL_FRect d{dst.x - m_area.x, dst.y - m_area.y, dst.w, dst.h};
    SDL_SetTextureAlphaModFloat(tex, alpha);
    SDL_RenderTexture(m_renderer, tex, nullptr, &d);
    SDL_SetTextureAlphaModFloat(tex, 1.0f);
}

void SdlPlayer::fillRect(const RectF& r, Color c) {
    SDL_SetRenderDrawColor(m_renderer, c.r, c.g, c.b, c.a);
    const SDL_FRect d{r.x - m_area.x, r.y - m_area.y, r.w, r.h};
    SDL_RenderFillRect(m_renderer, &d);
}

float SdlPlayer::textWidth(const FontRef& ref, const std::string& text) {
    int w = 0, h = 0;
    if (TTF_Font* f = font(ref); f && !text.empty()) TTF_GetStringSize(f, text.c_str(), 0, &w, &h);
    return static_cast<float>(w) / m_pixelScale;
}

float SdlPlayer::fontHeight(const FontRef& ref) {
    TTF_Font* f = font(ref);
    // Высота строки — как в SDL2_ttf 2.22, которым собран INSTEAD (txt_layout: высота слова из
    // TTF_SizeUTF8 = TTF_FontHeight): FT_CEIL(ascender − descender). TTF_GetFontHeight SDL3_ttf
    // считает так же (сверено на 22 шрифтах тестовых экспортов, размеры 12–45: совпадает везде);
    // прежняя формула «ascent − descent + 1» давала на 1 px больше на части размеров («Фронтир»
    // 25 px: 29 вместо 28 — текст расползался вниз)
    return f ? static_cast<float>(TTF_GetFontHeight(f)) / m_pixelScale : 0.0f;
}

float SdlPlayer::lineSkip(const FontRef& ref) {
    TTF_Font* f = font(ref);
    return f ? static_cast<float>(TTF_GetFontLineSkip(f)) / m_pixelScale : 0.0f;
}

void SdlPlayer::drawText(const FontRef& ref, const std::string& text, Color c, float x, float y, float alpha) {
    SDL_Texture* tex = textTexture(text, font(ref), SDL_Color{c.r, c.g, c.b, c.a});
    if (!tex) return;
    float w, h;
    SDL_GetTextureSize(tex, &w, &h);
    const SDL_FRect dst{x - m_area.x, y - m_area.y, w / m_pixelScale, h / m_pixelScale};  // надпись в пикселях окна — 1:1
    SDL_SetTextureAlphaModFloat(tex, alpha);
    SDL_RenderTexture(m_renderer, tex, nullptr, &dst);
    SDL_SetTextureAlphaModFloat(tex, 1.0f);
}

void SdlPlayer::setClip(const RectF* clip) {
    if (!clip) {
        SDL_SetRenderClipRect(m_renderer, nullptr);
        return;
    }
    const SDL_Rect r{static_cast<int>(clip->x - m_area.x), static_cast<int>(clip->y - m_area.y), static_cast<int>(clip->w), static_cast<int>(clip->h)};
    SDL_SetRenderClipRect(m_renderer, &r);
}

// ============================================================================ сценарий (тесты)

bool SdlPlayer::saveScreenshot(const std::string& path) {
    renderFrame();
    // всё окно, с полями: при логической раскладке SDL читал бы только экран темы
    SDL_SetRenderLogicalPresentation(m_renderer, 0, 0, SDL_LOGICAL_PRESENTATION_DISABLED);
    SDL_Surface* s = SDL_RenderReadPixels(m_renderer, nullptr);
    SDL_SetRenderLogicalPresentation(m_renderer, m_logicalW, m_logicalH, SDL_LOGICAL_PRESENTATION_LETTERBOX);
    if (!s) return false;
    const bool ok = IMG_SavePNG(s, path.c_str());
    SDL_DestroySurface(s);
    SDL_RenderPresent(m_renderer);
    return ok;
}

bool SdlPlayer::scriptCommand(const std::string& line) {
    struct CommandEntries {
        size_t count = 0;
        size_t*& active;
        size_t* parent;
        explicit CommandEntries(size_t*& slot) : active(slot), parent(std::exchange(slot, &count)) {}
        ~CommandEntries() { active = parent; }
    } entries(m_scriptEntryCount);

    auto starts = [&](const char* p) { return line.rfind(p, 0) == 0; };
    PlayerEngine& engine = m_session->engine();
    auto findObj = [&](const std::vector<PlayerEngine::ObjectView>& list, const std::string& label) {
        for (const auto& o : list) if (o.disp.rfind(label, 0) == 0) return o.instanceId;
        return std::string();
    };
    const PlayerEngine::PageView v = engine.view();
    m_page10Click = m_page10TransitionLog.is_open() && line == "click:960,540"
        && v.pageId == "e40f707a-3934-43b4-b302-9ea6b4461531";
    bool ok = true;
    if (starts("c:")) {
        ok = false;
        for (size_t i = 0; i < v.choices.size(); ++i) {
            if (v.choices[i].text.rfind(line.substr(2), 0) == 0) { ok = m_session->choose(static_cast<int>(i)); break; }
        }
    } else if (starts("o:")) {
        // команды сценария — через Session, как щелчки игрока (журнал прохождения их видит)
        const std::string id = findObj(v.sceneObjects, line.substr(2));
        m_session->clearSelection();
        ok = !id.empty() && m_session->clickObject(id);
    } else if (starts("i:")) {
        const std::string id = findObj(v.inventory, line.substr(2));
        m_session->clearSelection();
        // menu срабатывает с первого щелчка; остальное — выбрать и осмотреть
        ok = !id.empty() && m_session->clickItem(id) && (engine.isMenuItem(id) || m_session->clickItem(id));
    } else if (starts("u:")) {
        const auto gt = line.find('>');
        const std::string a = findObj(v.inventory, line.substr(2, gt - 2));
        const std::string bObj = findObj(v.sceneObjects, line.substr(gt + 1));
        const std::string bItem = bObj.empty() ? findObj(v.inventory, line.substr(gt + 1)) : "";
        m_session->clearSelection();
        ok = !a.empty() && (!bObj.empty() || !bItem.empty()) && m_session->clickItem(a)
             && (!bObj.empty() ? m_session->clickObject(bObj) : m_session->clickItem(bItem));
    } else if (starts("start:")) {
        engine.start(line.substr(6));  // начать с указанной страницы (проверка отдельных сцен)
    } else if (starts("give:")) {
        ok = engine.giveItem(line.substr(5));  // положить объект (по имени) в инвентарь — подготовка сцены
    } else if (starts("set:")) {
        const auto eq = line.find('=');
        engine.setVariable(line.substr(4, eq - 4), engine.evaluate(line.substr(eq + 1)));
    } else if (starts("settle:")) {
        // как wait:, но без обновления сессии после команды (refresh/afterCommand закрывают
        // экран вариантов): дать доиграть анимации перед снимком, ничего не меняя
        for (int ms = std::stoi(line.substr(7)); ms > 0; ms -= 16) {
            SDL_Delay(16);
            m_screen->update(16);
        }
    } else if (starts("wait:")) {
        for (int ms = std::stoi(line.substr(5)); ms > 0; ms -= 16) {
            SDL_Delay(16);  // настоящее время: эффекты спрайтов идут по часам SDL
            m_screen->update(16);
        }
    } else if (starts("click:")) {
        float x = 0, y = 0;
        std::sscanf(line.c_str() + 6, "%f,%f", &x, &y);
        renderFrame();
        m_screen->click(x, y, false);
    } else if (starts("drag:")) {
        // перетаскивание левой кнопкой: drag:x,y,dy — нажать в (x,y), сдвинуть на dy, отпустить
        float x = 0, y = 0, dy = 0;
        std::sscanf(line.c_str() + 5, "%f,%f,%f", &x, &y, &dy);
        renderFrame();
        m_screen->press(x, y);
        for (int i = 1; i <= 10; ++i) m_screen->mouseMove(x, y + dy * i / 10);
        m_screen->release(x, y + dy);
    } else if (starts("clickobj:") || starts("clickinv:")) {
        // щелчок мышью по объекту (ссылке или спрайту) или предмету — по его подписи
        const bool inv = starts("clickinv:");
        const std::string id = findObj(inv ? v.inventory : v.sceneObjects, line.substr(9));
        renderFrame();
        float x = 0, y = 0;
        ok = m_screen->hitCenter(id, inv, x, y);
        if (ok) m_screen->click(x, y, false);
    } else if (starts("clickchoice:") || starts("hoverchoice:")) {
        // переход с номером N (-1 — заголовок комнаты): щелчок или наведение мыши. text=<фрагмент>
        // вместо номера — доступный вариант, в тексте которого есть фрагмент (исходный текст книги,
        // до типографики; ровно один такой) — действие choose раннера дифференциальных тестов
        renderFrame();
        float x = 0, y = 0;
        const std::string arg = line.substr(line.find(':') + 1);
        int index = -2;
        if (arg.rfind("text=", 0) == 0) {
            const std::string fragment = arg.substr(5);
            int found = 0;
            for (const auto& c : engine.screen().choices) {
                if (c.enabled && !fragment.empty() && c.text.find(fragment) != std::string::npos) { index = c.index; ++found; }
            }
            if (found != 1) index = -2;  // нет такого варианта или их несколько — не выполнено
        } else {
            index = std::stoi(arg);
        }
        ok = index != -2 && m_screen->choiceCenter(index, x, y);
        if (ok && starts("click")) m_screen->click(x, y, false);
        if (ok && starts("hover")) m_screen->mouseMove(x, y);
    } else if (starts("hoverobj:") || starts("hoverinv:")) {
        const bool inv = starts("hoverinv:");
        const std::string id = findObj(inv ? v.inventory : v.sceneObjects, line.substr(9));
        renderFrame();
        float x = 0, y = 0;
        ok = m_screen->hitCenter(id, inv, x, y);
        if (ok) m_screen->mouseMove(x, y);
    } else if (starts("menu:")) {
        // щелчок мышью по пункту открытого меню с номером N (0 — первый)
        renderFrame();
        float x = 0, y = 0;
        ok = m_screen->menuItemCenter(std::stoi(line.substr(5)), x, y);
        if (ok) m_screen->click(x, y, false);
    } else if (starts("wheel:")) {
        renderFrame();
        SDL_Event e{};
        e.type = SDL_EVENT_MOUSE_WHEEL;
        e.wheel.y = std::stof(line.substr(6));
        e.wheel.direction = SDL_MOUSEWHEEL_NORMAL;
        e.wheel.windowID = SDL_GetWindowID(m_window);
        handleEvent(e);
    } else if (starts("hover:")) {
        float x = 0, y = 0;
        std::sscanf(line.c_str() + 6, "%f,%f", &x, &y);
        renderFrame();
        m_screen->mouseMove(x, y);
    } else if (starts("key:")) {
        const std::string k = line.substr(4);
        using Key = GameScreen::Key;
        if (k == "esc") m_screen->key(Key::Escape);
        else if (k == "f5") m_screen->key(Key::Save);
        else if (k == "f9") m_screen->key(Key::Load);
        else if (k == "space") m_screen->key(Key::Space);
        else if (k.size() == 1 && k[0] >= '0' && k[0] <= '9') m_screen->key(Key::Digit, k[0] - '0');
        else ok = false;  // незнакомая клавиша — команда не выполнена (раньше std::stoi бросал исключение)
        renderFrame();
    } else if (starts("shot:")) {
        ok = saveScreenshot(line.substr(5));
    } else if (starts("advance-until:")) {
        // advance-until:условие,щелчков,x,y — щёлкать в (x,y), пока не выполнится условие (не
        // больше заданного числа щелчков; условие, выполненное сразу, — ни одного щелчка). Каждый
        // щелчок — обычная команда click: со своим снимком state-log: раннер дифференциальных тестов
        // сверяет по ним порции с INSTEAD. Условия: choices — открыт экран вариантов; page_end —
        // показана последняя порция страницы (или страница сменилась, или экран не страница);
        // page_change — другая страница; end_screen — показан экран конца VN (endScreenShown:
        // текст концовки дочитан; в INSTEAD — комната _choices с одним _try_again). Те же, что у
        // действия advance_until раннера: их понимает и трасса INSTEAD. Не выполнено — [НЕ ВЫПОЛНЕНО]
        std::string until;
        int maxClicks = 0;
        float x = 0, y = 0;
        {
            const std::string args = line.substr(14);
            const auto comma = args.find(',');
            until = args.substr(0, comma);
            if (comma == std::string::npos || std::sscanf(args.c_str() + comma + 1, "%d,%f,%f", &maxClicks, &x, &y) != 3) until.clear();
        }
        const std::string startPage = engine.screen().pageId;
        auto reached = [&]() {
            const nlb::presentation::ScreenModel screen = engine.screen();
            if (until == "choices") return m_screen->choicesScreenShown();
            if (until == "page_change") return screen.pageId != startPage;
            if (until == "end_screen") return m_screen->endScreenShown();
            // page_end: последняя порция или уже не страница
            return !m_screen->portionState().more || m_screen->choicesScreenShown() || m_screen->messageShown()
                   || screen.pageId != startPage;
        };
        ok = until == "choices" || until == "page_end" || until == "page_change" || until == "end_screen";
        if (!ok) {
            std::cerr << "advance-until: неизвестное условие или формат: " << line
                      << " (условия: choices, page_end, page_change, end_screen)" << std::endl;
        }
        if (ok) {
            char click[64];
            std::snprintf(click, sizeof(click), "click:%g,%g", x, y);
            for (int i = 0; i < maxClicks && !reached() && !m_screen->quitRequested(); ++i) scriptCommand(click);
            ok = reached();
        }
    } else if (!line.empty() && line[0] != '#') {
        ok = false;
    }
    // advance-until: — как click: (refresh закрыл бы экран вариантов, ради которого листали)
    if (!starts("shot:") && !starts("settle:") && !starts("click") && !starts("hover") && !starts("key:") && !starts("wheel:") && !starts("menu:")
        && !starts("advance-until:")) {
        m_session->refresh();
        m_screen->afterCommand();
    }
    std::cout << (ok ? "" : "[НЕ ВЫПОЛНЕНО] ") << line << std::endl;
    const size_t index = ++m_commandIndex;
    if (m_page10Click) {
        m_page10Click = false;
        m_page10TransitionLog << "{\"event\":\"snapshot_begin\",\"input_ref\":\"sdl:index:"
                              << index << "\"}\n";
        m_page10TransitionLog.flush();
        if (!m_page10TransitionLog) throw std::ios_base::failure("Could not write page10 transitions");
    }
    if (entries.count) writeAutoEntries(index, entries.count);
    writeState(index, line, ok);
    return ok;
}

namespace {
/// Значение переменной книги в JSON: число, логическое, строка или null
std::string variableJson(const cparse::packToken& value) {
    namespace json = nlb::presentation::json;
    switch (value->type) {
        case cparse::NONE: return "null";
        case cparse::BOOL: return value.asBool() ? "true" : "false";
        case cparse::INT:  return std::to_string(value.asInt());
        case cparse::REAL: {
            const double d = value.asDouble();
            if (!std::isfinite(d)) return "null";  // nan/inf в JSON нет
            char buf[64];
            std::snprintf(buf, sizeof(buf), "%.17g", d);
            return buf;
        }
        case cparse::STR:  return json::str(value.asString());
        default:           return json::str(value.str());
    }
}
}

void SdlPlayer::writeState(size_t index, const std::string& command, bool ok) {
    if (!m_stateLog.is_open()) return;
    namespace json = nlb::presentation::json;
    // только чтение: снимок модели экрана, порций и переменных, без обновлений и перерисовки
    PlayerEngine& engine = m_session->engine();
    const nlb::presentation::ScreenModel screen = engine.screen();
    const auto portion = m_screen->portionState();
    // screen — что на экране, а не свойство страницы: текст концовки, пока его читают, — "page"
    // (как в INSTEAD), "finished" — только показанный экран конца VN. «Ходов больше нет» — поле
    // finished (= model.finished) — уже на первой порции концовки
    const char* kind = m_screen->messageShown() ? "message"
                     : m_screen->choicesScreenShown() ? "choices"
                     : m_screen->endScreenShown() ? "finished" : "page";
    std::string r = "{\"schema\":1";
    r += ",\"index\":" + std::to_string(index) + ",\"command\":" + json::str(command);
    r += ",\"ok\":" + std::string(ok ? "true" : "false");
    r += ",\"pageId\":" + json::str(screen.pageId) + ",\"screen\":" + json::str(kind);
    r += ",\"finished\":" + std::string(screen.finished ? "true" : "false");
    r += ",\"portion\":{\"index\":" + std::to_string(portion.index) + ",\"count\":" + std::to_string(portion.count) +
         ",\"more\":" + (portion.more ? "true" : "false") + ",\"visible\":" + json::paragraphs(portion.visible) + "}";
    r += ",\"variables\":{";
    std::vector<std::string> names = m_options.stateVars;
    if (names.size() == 1 && names[0] == "*") names = engine.variableNames();
    bool first = true;
    for (const auto& name : names) {
        if (name.empty() || !engine.hasVariable(name)) continue;
        r += (first ? "" : ",") + json::str(name) + ":" + variableJson(engine.getVariable(name));
        first = false;
    }
    r += "},\"model\":" + json::screenModel(screen) + "}";
    m_stateLog << r << '\n';
    m_stateLog.flush();
    if ((m_autoEntryLog.is_open() || m_page10TransitionLog.is_open()) && !m_stateLog) {
        throw std::ios_base::failure("Не записан снимок --state-log");
    }
}

void SdlPlayer::writeAutoEntries(size_t index, size_t count) {
    const auto ref = json::str("sdl:index:" + std::to_string(index));
    const auto source = json::str(wolvesContainer);
    const auto target = json::str(wolvesEntryPage);
    const auto edge = json::str(std::string("enter:") + wolvesContainer);
    for (size_t i = 0; i < count; ++i) {
        m_autoEntryLog << "{\"event\":\"edge_followed\",\"input_ref\":" << ref
                       << ",\"edge_id\":" << edge << ",\"source_page\":" << source
                       << ",\"target_page\":" << target << ",\"trigger\":\"auto\"}\n";
    }
    m_autoEntryLog.flush();
    if (!m_autoEntryLog) throw std::ios_base::failure("Не записан edge_followed");
    m_autoEntryLog << "{\"event\":\"snapshot_begin\",\"input_ref\":" << ref << "}\n";
    m_autoEntryLog.flush();
    if (!m_autoEntryLog) throw std::ios_base::failure("Не записан snapshot_begin");
}

bool SdlPlayer::runScript() try {
    namespace json = nlb::presentation::json;
    std::ifstream in(FileUtils::nativePath(m_options.scriptPath));
    if (!in) { std::cerr << "Нет сценария: " << m_options.scriptPath << std::endl; return false; }
    const char* entryPath = std::getenv("NLB_TEST_SDL_AUTO_ENTRY_LOG");
    if (entryPath && *entryPath) {
        const auto destination = std::filesystem::path(FileUtils::nativePath(entryPath));
        const auto snapshot = std::filesystem::path(FileUtils::nativePath(m_options.stateLogPath));
        if (snapshot.empty() || std::filesystem::exists(std::filesystem::symlink_status(destination))
            || std::filesystem::weakly_canonical(destination) == std::filesystem::weakly_canonical(snapshot)) {
            std::cerr << "Для NLB_TEST_SDL_AUTO_ENTRY_LOG нужен новый отдельный файл и --state-log\n";
            return false;
        }
        m_autoEntryLog.open(destination, std::ios::binary);
        if (!m_autoEntryLog) throw std::ios_base::failure("Не открыть NLB_TEST_SDL_AUTO_ENTRY_LOG");
        m_session->engine().setAutoTraverseObserver([this](const std::string& source, const std::string& target) {
            if (m_scriptEntryCount && source == wolvesContainer && target == wolvesEntryPage) {
                ++*m_scriptEntryCount;
            }
        });
    }
    if (const char* path = std::getenv("NLB_TEST_SDL_PAGE10_TRANSITIONS"); path && *path) {
        const auto destination = std::filesystem::path(FileUtils::nativePath(path));
        const auto snapshot = std::filesystem::path(FileUtils::nativePath(m_options.stateLogPath));
        if (snapshot.empty() || std::filesystem::exists(std::filesystem::symlink_status(destination))
            || std::filesystem::weakly_canonical(destination) == std::filesystem::weakly_canonical(snapshot)) {
            std::cerr << "NLB_TEST_SDL_PAGE10_TRANSITIONS requires a new separate file and --state-log\n";
            return false;
        }
        m_page10TransitionLog.open(destination, std::ios::binary);
        if (!m_page10TransitionLog) throw std::ios_base::failure("Could not open page10 transitions");
        m_session->engine().setLinkObserver(
            [this](const std::string& edge, const std::string& source, const std::string& target,
                   bool automatic, const char* moduleChange) {
                if (!m_page10Click) return;
                m_page10TransitionLog << "{\"event\":\"edge_followed\",\"input_ref\":\"sdl:index:"
                    << m_commandIndex + 1 << "\",\"edge_id\":" << json::str(edge)
                    << ",\"source_page\":" << json::str(source) << ",\"target_page\":" << json::str(target)
                    << ",\"trigger\":" << json::str(automatic ? "auto" : "choice")
                    << ",\"module_change\":" << json::str(moduleChange) << "}\n";
            });
    }
    if (!m_options.stateLogPath.empty()) {
        m_stateLog.open(FileUtils::nativePath(m_options.stateLogPath), std::ios::binary | std::ios::trunc);
        // запрошенный снимок не пишется — сценарий не выполняется: иначе тест прошёл бы без
        // диагностики (код возврата 2, как у невыполненной команды)
        if (!m_stateLog) {
            std::cerr << "Не открыть --state-log: " << m_options.stateLogPath << std::endl;
            return false;
        }
        writeState(0, "", true);  // состояние до первой команды
    }
    std::string line;
    bool all = true;
    while (std::getline(in, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty() || line[0] == '#') continue;
        all = scriptCommand(line) && all;
        if (m_screen->quitRequested()) { std::cout << "ВЫХОД" << std::endl; break; }
    }
    return all;
} catch (const std::ios_base::failure& error) {
    std::cerr << error.what() << '\n';
    return false;
} catch (const std::filesystem::filesystem_error& error) {
    std::cerr << error.what() << '\n';
    return false;
}
