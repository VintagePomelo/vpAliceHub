#define SDL_MAIN_HANDLED
#include <SDL.h>
#include <dirent.h>
#include <dlfcn.h>
#include <limits.h>
#include <setjmp.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>

#include "mixer.h"
#include "system4.h"

extern const char *SDL_OHOSGetInternalStoragePath(void);
extern int vintage_pomelo_xsystem4_main(int argc, char **argv);
extern void vintage_pomelo_xsystem4_end_session(void);

#define PLUGIN_EXPORT __attribute__((visibility("default")))

static atomic_bool shutting_down;
static jmp_buf exit_target;
static int exit_code;
static char last_error[4096];

static void record_error(const char *message)
{
	snprintf(last_error, sizeof(last_error), "%s", message);
	SDL_LogError(SDL_LOG_CATEGORY_APPLICATION, "[AliceHub] %s", message);
}

static void return_to_host(int status)
{
	exit_code = status;
	longjmp(exit_target, 1);
}

static void *legacy_library;

struct legacy_engine {
	const char *library;
	const char *entry;
};

static bool ends_with(const char *name, const char *suffix)
{
	size_t name_len = strlen(name);
	size_t suffix_len = strlen(suffix);
	return name_len >= suffix_len && !strcasecmp(name + name_len - suffix_len, suffix);
}

static struct legacy_engine detect_legacy_engine(const char *game_dir)
{
	struct legacy_engine engine = { NULL, NULL };
	bool system4 = false, system35 = false, scenario = false, graphics = false;
	DIR *dir = opendir(game_dir);
	if (!dir)
		return engine;

	struct dirent *file;
	while ((file = readdir(dir))) {
		if (file->d_type == DT_DIR)
			continue;
		const char *name = file->d_name;
		if (!strcasecmp(name, "System39.ain") || !strcasecmp(name, "System39.ini")
			|| !strcasecmp(name, "ADISK.ALD") || ends_with(name, "SA.ALD")
			|| ends_with(name, "SA_CHS.ALD")) {
			system35 = true;
		} else if (ends_with(name, ".ain") || !strcasecmp(name, "AliceStart.ini")
			|| !strcasecmp(name, "AliceStart.CHS") || !strcasecmp(name, "System40.ini")) {
			system4 = true;
		} else if (!strcasecmp(name, "ADISK.DAT") || !strcasecmp(name, "GDISK.DAT")
			|| !strcasecmp(name, "AGAME.DAT")) {
			scenario = true;
		} else if (!strcasecmp(name, "ACG.DAT") || !strcasecmp(name, "AG00.DAT")
			|| !strcasecmp(name, "system3.ini")
			|| (strlen(name) == 8 && !strncasecmp(name, "ACG", 3)
				&& name[3] >= '0' && name[3] <= '9' && ends_with(name, ".DAT"))) {
			graphics = true;
		}
	}
	closedir(dir);

	if (!system4 && system35)
		engine = (struct legacy_engine){ "libalicehub_system35.so", "vintage_pomelo_system35_run" };
	else if (!system4 && scenario && graphics)
		engine = (struct legacy_engine){ "libalicehub_system3.so", "vintage_pomelo_system3_run" };
	return engine;
}

static int run_legacy_engine(struct legacy_engine engine, const char *game_dir)
{
	Dl_info info;
	char path[PATH_MAX];
	const char *slash = NULL;
	if (dladdr((const void *)run_legacy_engine, &info) && info.dli_fname)
		slash = strrchr(info.dli_fname, '/');
	int len = slash ? snprintf(path, sizeof(path), "%.*s/%s", (int)(slash - info.dli_fname),
	                          info.dli_fname, engine.library) :
	                  snprintf(path, sizeof(path), "%s", engine.library);
	if (len < 0 || (size_t)len >= sizeof(path)) {
		record_error("AliceHub engine path is too long");
		return 1;
	}
	legacy_library = dlopen(path, RTLD_NOW | RTLD_LOCAL);
	if (!legacy_library) {
		record_error(dlerror());
		return 1;
	}
	int (*run)(const char *) = dlsym(legacy_library, engine.entry);
	if (!run) {
		record_error(dlerror());
		return 1;
	}
	SDL_Log("[AliceHub] Starting %s", engine.library);
	return run(game_dir);
}

PLUGIN_EXPORT int runner_main(int argc, char **argv)
{
	const char *storage = SDL_OHOSGetInternalStoragePath();
	if (storage && *storage)
		setenv("XSYSTEM4_HOME", storage, 0);

	atomic_store(&shutting_down, false);
	last_error[0] = '\0';
	if (argc < 2 || !argv[1]) {
		record_error("AliceHub requires a game directory");
		return 1;
	}
	struct legacy_engine engine = detect_legacy_engine(argv[1]);
	if (engine.library)
		return run_legacy_engine(engine, argv[1]);

	SDL_Log("[AliceHub] System 4 started");
	int result;
	do {
		sys_error_handler = record_error;
		sys_exit_handler = return_to_host;
		if (setjmp(exit_target) == 0)
			result = vintage_pomelo_xsystem4_main(argc, argv);
		else
			result = exit_code;
		sys_error_handler = NULL;
		sys_exit_handler = NULL;
		vintage_pomelo_xsystem4_end_session();
	} while (result == 0 && !atomic_load(&shutting_down));
	mixer_shutdown();
	return result;
}

PLUGIN_EXPORT void requestShutdown(void)
{
	atomic_store(&shutting_down, true);
	SDL_Event event;
	SDL_zero(event);
	event.type = SDL_QUIT;
	SDL_PushEvent(&event);
}

PLUGIN_EXPORT int isShutdownRequested(void)
{
	return atomic_load(&shutting_down);
}

PLUGIN_EXPORT void cleanupSDL(void)
{
	SDL_Quit();
	if (legacy_library) {
		dlclose(legacy_library);
		legacy_library = NULL;
	}
}

PLUGIN_EXPORT const char *get_last_ruby_error(void)
{
	return last_error[0] ? last_error : NULL;
}
