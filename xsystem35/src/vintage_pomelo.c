#include <SDL.h>
#include <unistd.h>

int xsystem35_main(int argc, char **argv);

__attribute__((visibility("default")))
int vintage_pomelo_system35_run(const char *game_dir)
{
	char *arguments[] = { "xsystem35", "-gamedir", (char *)game_dir, NULL };
	const char *font = "/system/fonts/NotoSansCJK-Regular.ttc";
	if (access(font, R_OK) == 0) {
		SDL_setenv("XSYSTEM35_FONT_GOTHIC", font, 0);
		SDL_setenv("XSYSTEM35_FONT_MINCHO", font, 0);
	}
	return xsystem35_main(3, arguments);
}
