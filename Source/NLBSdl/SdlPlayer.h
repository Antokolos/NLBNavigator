#pragma once

#include <fstream>
#include <map>
#include <memory>
#include <string>
#include <vector>

#include <SDL3/SDL.h>
#include <SDL3_ttf/SDL_ttf.h>

#include "nlb/presentation/GameScreen.h"

namespace nlb::presentation { class Session; }
namespace nlb::audio { class SdlAudioBackend; }

/**
 * @brief Графический проигрыватель книг NLB на SDL3 (nlb_sdl).
 *
 * Экран игры — общий nlb::presentation::GameScreen (тот же, что в Unreal и Godot); здесь только
 * окно, рисование его командами средствами SDL (SdlScreenRenderer), ввод и звук SDL3_mixer.
 * Логический экран 1920×1080 вписывается в окно с полями.
 */
class SdlPlayer : public nlb::presentation::IScreenRenderer {
public:
    struct Options {
        std::string bookPath;                    ///< каталог книги или .nlbpack (UTF-8)
        PlayerEngine::ExportMode exportMode = PlayerEngine::ExportMode::VN;
        std::string fontPath;                    ///< шрифт проигрывателя (меню; запасной для темы)
        std::string themeDir;                    ///< каталог темы игры INSTEAD; пусто — тема по умолчанию
        std::string baseThemeDir;                ///< базовая тема: оформление по умолчанию
        bool sound = true;
        std::string savesDir;                    ///< пусто — сохранения недоступны
        std::string achievementsPath;
        std::string scriptPath;                  ///< для тестов: команды и снимки экрана
        /// --state-log: после каждой команды сценария — строка JSON со снимком состояния (для
        /// тестов; только чтение, на игру не влияет). Схема — docs/state-log.md
        std::string stateLogPath;
        /// --state-vars: какие переменные книги писать в снимок (через запятую; «*» — все)
        std::vector<std::string> stateVars;
        /// --deterministic[=n]: воспроизводимая случайность, как у nlb_main (-1 — выключена, иначе
        /// начало счётчика): маршруты книг с RND/SHUFFLE (Frontier, «Варвар») и сверка с INSTEAD
        int64_t deterministicStart = -1;
        int windowWidth = 1280, windowHeight = 720;
        bool fullscreen = false;                 ///< --fullscreen: сразу во весь экран (F11 — переключить)
        float textScale = 1.0f;                  ///< --text-scale: размер текста (1 — как в теме; меню главнее)
        std::string logPath;                     ///< --log: журнал прохождения, как у nlb_main
        std::vector<std::string> platforms;      ///< --platform steam|epic|log[:файл] (можно несколько)
        std::string platformConfig;              ///< --platform-config: platform.ini (иначе — из книги)
        std::vector<std::string> args;           ///< командная строка (EOS: код входа от Epic Games Launcher)
        /// Варианты отдельным экраном: окно показывает только текст, а дочитав его (пробел или
        /// щелчок), игрок видит список вариантов посередине экрана. Иначе — варианты в окне текста
        bool choicesScreen = false;
        /// Переходы между сценами (dissolve, как в INSTEAD): -1 — по умолчанию (есть, а в сценарии
        /// --script нет, чтобы снимки не попадали на середину перехода), 0/1 — --no-transitions /
        /// --transitions
        int transitions = -1;
    };

    explicit SdlPlayer(Options options);
    ~SdlPlayer() override;
    /// Код возврата процесса
    int run();

    // ---- IScreenRenderer: рисование команд GameScreen средствами SDL
    bool imageSize(const std::string& path, float& w, float& h) override;
    void drawImage(const std::string& path, const nlb::presentation::RectF& dst, float alpha) override;
    void fillRect(const nlb::presentation::RectF& r, nlb::presentation::Color c) override;
    float textWidth(const nlb::presentation::FontRef& font, const std::string& text) override;
    float fontHeight(const nlb::presentation::FontRef& font) override;
    float lineSkip(const nlb::presentation::FontRef& font) override;
    void drawText(const nlb::presentation::FontRef& font, const std::string& text, nlb::presentation::Color c,
                  float x, float y, float alpha) override;
    void setClip(const nlb::presentation::RectF* clip) override;
    float pixelScale() const override { return m_pixelScale; }
    bool hasSnapshot() const override { return m_snapshotValid; }
    void drawSnapshot(float alpha) override;

    /// Ошибка запуска: в журнал, а на Android — и окном сообщения
    static void fatal(const std::string& message);

private:
    bool init();
    void shutdown();
    void loop();
    void handleEvent(SDL_Event& e);
    void renderFrame();

    TTF_Font* font(const nlb::presentation::FontRef& ref);
    TTF_Font* openFont(const std::string& path, float size);
    SDL_Texture* textureFor(const std::string& path);
    SDL_Texture* textTexture(const std::string& text, TTF_Font* font, SDL_Color color);

    bool runScript();
    bool scriptCommand(const std::string& line);
    /// Строка --state-log после команды сценария (index — номер команды, с 1; 0 — начало)
    void writeState(size_t index, const std::string& command, bool ok);
    std::ofstream m_stateLog;
    std::ofstream m_autoEntryLog;
    std::ofstream m_page10TransitionLog;
    bool m_page10Click = false;
    size_t* m_scriptEntryCount = nullptr;
    void writeAutoEntries(size_t index, size_t count);
    size_t m_commandIndex = 0;
    bool saveScreenshot(const std::string& path);

    Options m_options;
    SDL_Window* m_window = nullptr;
    SDL_Renderer* m_renderer = nullptr;
    std::string m_fontPath;
    bool m_quit = false;
    // геймпад: левый стик как крестовина — нажатие при отклонении и повтор, пока держат
    int m_stickDx = 0, m_stickDy = 0;
    Uint64 m_stickRepeatAt = 0;
    void stickRepeat(Uint64 now);
    float m_pixelScale = 1.0f;  ///< пикселей окна на единицу экрана 1920×1080 (текст — в этом масштабе)
    /// Переходы: кадр рисуется в текстуру m_frame (область экрана 1920×1080 в окне, в пикселях окна),
    /// перед началом перехода она копируется в m_snapshot — прежний кадр, который GameScreen
    /// накладывает на новые с убывающей прозрачностью
    bool m_transitions = false;
    SDL_Texture* m_frame = nullptr;
    SDL_Texture* m_snapshot = nullptr;
    bool m_frameValid = false, m_snapshotValid = false;
    void ensureFrameTextures(int w, int h);
    /// Экран темы (GameScreen::screenArea) — логический размер окна; координаты экрана 1920×1080
    /// сдвигаются на его начало (m_area.x/y) при рисовании и обратно — для мыши
    nlb::presentation::RectF m_area{0, 0, 1920, 1080};
    int m_logicalW = 0, m_logicalH = 0;      ///< логический размер окна и текстур кадра
    int m_frameLogicalW = 0, m_frameLogicalH = 0;
    void updateArea();
    std::unique_ptr<nlb::presentation::IMediaSource> m_media;
    std::unique_ptr<nlb::audio::SdlAudioBackend> m_audio;
    std::unique_ptr<nlb::presentation::Session> m_session;
    std::unique_ptr<nlb::presentation::GameScreen> m_screen;

    std::map<std::string, SDL_Texture*> m_images;
    std::map<std::string, SDL_Texture*> m_texts;
    std::map<std::string, TTF_Font*> m_fonts;                           ///< "файл|размер"
    std::map<std::string, std::shared_ptr<std::string>> m_fontData;     ///< шрифты из пакета
};
