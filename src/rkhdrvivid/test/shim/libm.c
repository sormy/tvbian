/* bionic's libm.so as the HDR library links it */
#include <math.h>
#define FORWARD(ret, name, params, args)                                                           \
	ret shim_##name params                                                                     \
	{                                                                                          \
		return name args;                                                                  \
	}                                                                                          \
	__asm__(".symver shim_" #name "," #name "@LIBC");
FORWARD(double, exp2, (double x), (x))
FORWARD(float, exp2f, (float x), (x))
FORWARD(float, expf, (float x), (x))
FORWARD(double, ldexp, (double x, int e), (x, e))
FORWARD(float, log10f, (float x), (x))
FORWARD(double, pow, (double x, double y), (x, y))
FORWARD(float, powf, (float x, float y), (x, y))
