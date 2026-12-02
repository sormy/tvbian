/*
 * A copy of a bionic library glibc can load: its .init_array holds an unrelocated null entry,
 * which bionic's linker skips and glibc's would call. The copy's DT_INIT_ARRAYSZ reads 0.
 *
 *     loadable <library.so> <copy.so>
 */
#include <elf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned char *read_file(const char *path, size_t *size)
{
	FILE *f = fopen(path, "rb");
	unsigned char *data;

	if (!f || fseek(f, 0, SEEK_END) || (*size = ftell(f)) == (size_t)-1 ||
	    fseek(f, 0, SEEK_SET))
		return NULL;
	data = malloc(*size);
	if (data && fread(data, 1, *size, f) != *size) {
		free(data);
		data = NULL;
	}
	fclose(f);
	return data;
}

/* The .dynamic section's entries, from the section headers */
static Elf64_Dyn *dynamic_section(unsigned char *elf, size_t size)
{
	const Elf64_Ehdr *eh = (const Elf64_Ehdr *)elf;
	int i;

	if (size < sizeof(*eh) || memcmp(eh->e_ident, ELFMAG, SELFMAG) ||
	    eh->e_ident[EI_CLASS] != ELFCLASS64)
		return NULL;
	for (i = 0; i < eh->e_shnum; i++) {
		const Elf64_Shdr *sh =
		    (const Elf64_Shdr *)(elf + eh->e_shoff + i * eh->e_shentsize);

		if (sh->sh_type == SHT_DYNAMIC && sh->sh_offset + sh->sh_size <= size)
			return (Elf64_Dyn *)(elf + sh->sh_offset);
	}
	return NULL;
}

int main(int argc, char **argv)
{
	unsigned char *elf;
	Elf64_Dyn *dyn;
	size_t size;
	FILE *out;

	if (argc != 3) {
		fprintf(stderr, "usage: loadable <library.so> <copy.so>\n");
		return 2;
	}
	elf = read_file(argv[1], &size);
	if (!elf || !(dyn = dynamic_section(elf, size))) {
		fprintf(stderr, "%s: not a 64-bit ELF with a .dynamic section\n", argv[1]);
		return 1;
	}
	for (; dyn->d_tag != DT_NULL; dyn++)
		if (dyn->d_tag == DT_INIT_ARRAYSZ)
			break;
	if (dyn->d_tag == DT_NULL) {
		fprintf(stderr, "%s: no DT_INIT_ARRAYSZ\n", argv[1]);
		return 1;
	}
	dyn->d_un.d_val = 0;
	out = fopen(argv[2], "wb");
	if (!out || fwrite(elf, 1, size, out) != size || fclose(out)) {
		fprintf(stderr, "%s: not written\n", argv[2]);
		return 1;
	}
	return 0;
}
