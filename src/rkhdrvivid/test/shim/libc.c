/* bionic's libc.so as the HDR library links it: each symbol at version LIBC, forwarded to glibc */
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/time.h>

#define FORWARD(ret, name, params, args)                                                           \
	ret shim_##name params                                                                     \
	{                                                                                          \
		return name args;                                                                  \
	}                                                                                          \
	__asm__(".symver shim_" #name "," #name "@LIBC");

extern int __cxa_atexit(void (*f)(void *), void *arg, void *dso);
extern void __cxa_finalize(void *dso);

FORWARD(int, __cxa_atexit, (void (*f)(void *), void *a, void *d), (f, a, d))
FORWARD(int, atoi, (const char *s), (s))
FORWARD(void *, malloc, (size_t n), (n))
FORWARD(void *, memcpy, (void *d, const void *s, size_t n), (d, s, n))
FORWARD(void *, memset, (void *d, int c, size_t n), (d, c, n))
FORWARD(int, puts, (const char *s), (s))
FORWARD(int, gettimeofday, (struct timeval * t, void *z), (t, z))

void shim___cxa_finalize(void *d)
{
	__cxa_finalize(d);
}
__asm__(".symver shim___cxa_finalize,__cxa_finalize@LIBC");
void shim_free(void *p)
{
	free(p);
}
__asm__(".symver shim_free,free@LIBC");
void shim_exit(int c)
{
	exit(c);
}
__asm__(".symver shim_exit,exit@LIBC");
void shim___stack_chk_fail(void)
{
	fputs("hdrlab: stack canary changed\n", stderr);
}
__asm__(".symver shim___stack_chk_fail,__stack_chk_fail@LIBC");
/* the library's only property is its log level: HDRLAB_LOGLEVEL answers it */
int shim___system_property_get(const char *name, char *value)
{
	const char *level = getenv("HDRLAB_LOGLEVEL");
	value[0] = 0;
	if (level)
		strncpy(value, level, 91);
	return strlen(value);
}
__asm__(".symver shim___system_property_get,__system_property_get@LIBC");

int shim_printf(const char *f, ...)
{
	va_list ap;
	va_start(ap, f);
	int n = vfprintf(stderr, f, ap);
	va_end(ap);
	return n;
}
__asm__(".symver shim_printf,printf@LIBC");

int shim_sprintf(char *s, const char *f, ...)
{
	va_list ap;
	va_start(ap, f);
	int n = vsprintf(s, f, ap);
	va_end(ap);
	return n;
}
__asm__(".symver shim_sprintf,sprintf@LIBC");
