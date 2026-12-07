#include <SDL.h>
#include <memory>
#include <unistd.h>

#include "nact.h"
#include "vintage_pomelo.h"

int vintage_pomelo_system3_main(int argc, char **argv);
extern std::unique_ptr<NACT> g_nact;
extern SDL_Window *g_window;
extern SDL_Renderer *g_renderer;

extern "C" __attribute__((visibility("default")))
int vintage_pomelo_system3_run(const char *game_dir)
{
    if (chdir(game_dir) != 0)
        return 1;
    char program_name[] = "system3";
    char *arguments[] = { program_name, nullptr };
    int status = 1;
    try {
        status = vintage_pomelo_system3_main(1, arguments);
    } catch (const System3StartupError&) {
        // sys_error logged the failure before unwinding.
    }
    g_nact.reset();
    if (g_renderer)
        SDL_DestroyRenderer(g_renderer);
    if (g_window)
        SDL_DestroyWindow(g_window);
    g_renderer = nullptr;
    g_window = nullptr;
    return status;
}
