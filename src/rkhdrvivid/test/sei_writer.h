/* a CUVA SEI payload from syntax values, as FFmpeg's parser reads it; for the tests */
struct bit_writer {
	uint8_t *p;
	int bits;
};

static void put_bits(struct bit_writer *w, int n, unsigned v)
{
	for (int i = n - 1; i >= 0; i--, w->bits++)
		if (v >> i & 1)
			w->p[w->bits / 8] |= (uint8_t)(0x80 >> (w->bits % 8));
}

/* a CUVA SEI payload, as FFmpeg's parser reads it */
static int write_vivid(const struct vivid_syntax *v, uint8_t *buf)
{
	struct bit_writer w = {buf, 0};
	put_bits(&w, 8, v->system_start_code);
	put_bits(&w, 12, v->min_maxrgb);
	put_bits(&w, 12, v->avg_maxrgb);
	put_bits(&w, 12, v->var_maxrgb);
	put_bits(&w, 12, v->max_maxrgb);
	put_bits(&w, 1, v->tm_mode);
	if (v->tm_mode) {
		put_bits(&w, 1, v->tm_num - 1u);
		for (int i = 0; i < v->tm_num; i++) {
			const struct vivid_tm *t = &v->tm[i];
			put_bits(&w, 12, t->target_max);
			put_bits(&w, 1, t->base_enable);
			if (t->base_enable) {
				put_bits(&w, 14, t->m_p);
				put_bits(&w, 6, t->m_m);
				put_bits(&w, 10, t->m_a);
				put_bits(&w, 10, t->m_b);
				put_bits(&w, 6, t->m_n);
				put_bits(&w, 2, t->k1);
				put_bits(&w, 2, t->k2);
				put_bits(&w, 4, t->k3);
				put_bits(&w, 3, t->delta_mode);
				put_bits(&w, 7, t->delta);
			}
			put_bits(&w, 1, t->spline_enable);
			if (t->spline_enable) {
				put_bits(&w, 1, t->spline_num - 1u);
				for (int j = 0; j < t->spline_num; j++) {
					const struct vivid_spline *p = &t->spline[j];
					put_bits(&w, 2, p->th_mode);
					if (p->th_mode == 0 || p->th_mode == 2)
						put_bits(&w, 8, p->th_enable_mb);
					put_bits(&w, 12, p->th_enable);
					put_bits(&w, 10, p->th_delta1);
					put_bits(&w, 10, p->th_delta2);
					put_bits(&w, 8, p->enable_strength);
				}
			}
		}
	}
	put_bits(&w, 1, v->sat_flag);
	if (v->sat_flag) {
		put_bits(&w, 3, v->sat_num);
		for (int k = 0; k < v->sat_num; k++)
			put_bits(&w, 8, v->sat_gain[k]);
	}
	return (w.bits + 7) / 8 + 4; /* trailing bytes, as an SEI has */
}

static void random_vivid(struct vivid_syntax *v)
{
	memset(v, 0, sizeof(*v));
	v->system_start_code = 1;
	v->min_maxrgb = (uint16_t)(lrand48() % 4096), v->avg_maxrgb = (uint16_t)(lrand48() % 4096);
	v->var_maxrgb = (uint16_t)(lrand48() % 4096), v->max_maxrgb = (uint16_t)(lrand48() % 4096);
	v->tm_mode = (uint8_t)(lrand48() % 2);
	v->tm_num = (uint8_t)(1 + lrand48() % 2);
	for (int i = 0; i < 2; i++) {
		struct vivid_tm *t = &v->tm[i];
		t->target_max = (uint16_t)(lrand48() % 4096);
		t->base_enable = (uint8_t)(lrand48() % 2);
		t->m_p = (uint16_t)(lrand48() % 16384), t->m_m = (uint16_t)(lrand48() % 64);
		t->m_a = (uint16_t)(lrand48() % 1024), t->m_b = (uint16_t)(lrand48() % 1024);
		t->m_n = (uint16_t)(lrand48() % 64);
		t->k1 = (uint8_t)(lrand48() % 4), t->k2 = (uint8_t)(lrand48() % 4),
		t->k3 = (uint8_t)(lrand48() % 16);
		t->delta_mode = (uint8_t)(lrand48() % 8), t->delta = (uint8_t)(lrand48() % 128);
		t->spline_enable = (uint8_t)(lrand48() % 2),
		t->spline_num = (uint8_t)(1 + lrand48() % 2);
		for (int j = 0; j < 2; j++) {
			struct vivid_spline *p = &t->spline[j];
			p->th_mode = (uint8_t)(lrand48() % 4), p->th_enable_mb = (uint8_t)lrand48();
			p->th_enable = (uint16_t)(lrand48() % 4096),
			p->th_delta1 = (uint16_t)(lrand48() % 1024);
			p->th_delta2 = (uint16_t)(lrand48() % 1024),
			p->enable_strength = (uint8_t)lrand48();
		}
	}
	v->sat_flag = (uint8_t)(lrand48() % 2);
	v->sat_num = (uint8_t)(lrand48() % 8);
	for (int k = 0; k < 8; k++)
		v->sat_gain[k] = (uint8_t)lrand48();
}
