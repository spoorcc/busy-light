/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Host command line for the flow validator, the oracle of the corpus (plan 30 section 5.1).
 *
 *   flow_validate_cli [--compact] [--canonical | --to-compact] FILE...
 *   flow_validate_cli --dump-desc
 *
 * --compact     FILE holds the stored form as hexadecimal text, not JSON
 * --canonical   writes the canonical text of each flow
 * --to-compact  writes the stored form of each flow as hexadecimal text
 * Several files are also checked as one set of enabled flows.
 * Exit: 0 valid; 2 not valid, with "FLOW_ERR_x node=N offset=N" on stderr; 3 wrong use or a file
 * that cannot be read.
 */
#include <stdio.h>
#include <string.h>

#include "flow/flow_desc.h"
#include "flow/flow_export.h"
#include "flow/flow_parse.h"
#include "flow/flow_validate.h"

#define EXIT_VALID 0
#define EXIT_INVALID 2
#define EXIT_USE 3

static char text[2U * FLOW_FILE_MAX]; /* larger than a legal file, so that the size check runs */
static uint8_t bytes[FLOW_FILE_MAX];
static struct flow_doc doc;

static int nibble(char c)
{
	static const char hex[] = "0123456789abcdef";
	const char *p = (c != '\0') ? strchr(hex, c) : NULL;

	return (p != NULL) ? (int)(p - hex) : -1;
}

/* The number of bytes, or -1. White space between bytes is ignored. */
static long from_hex(size_t len)
{
	size_t n = 0U;
	size_t i = 0U;

	while (i < len) {
		if ((text[i] == '\n') || (text[i] == ' ')) {
			i++;
			continue;
		}
		if (((i + 1U) >= len) || (n == sizeof(bytes)) || (nibble(text[i]) < 0) ||
		    (nibble(text[i + 1U]) < 0)) {
			return -1;
		}
		bytes[n] = (uint8_t)((nibble(text[i]) * 16) + nibble(text[i + 1U]));
		n++;
		i += 2U;
	}
	return (long)n;
}

static void dump_desc(void)
{
	for (uint8_t t = 1U; t < (uint8_t)FLOW_N_END; t++) {
		const struct flow_node_desc *d = flow_desc(t);

		(void)printf("node %d %s", t, d->name);
		for (uint8_t i = 0U; i < (d->n_in + d->n_out); i++) {
			(void)printf(" %s:%s", (i < d->n_in) ? "in" : "out", d->ports[i].name);
		}
		(void)printf("\n");
		for (uint8_t i = 0U; i < d->n_params; i++) {
			const struct flow_param_desc *p = &d->params[i];

			(void)printf("param %d %d %s kind=%d %s lo=%ld hi=%ld default=%ld", t,
				     i + 1, p->name, p->kind, p->required ? "req" : "opt",
				     (long)p->lo, (long)p->hi, (long)p->dflt);
			for (int32_t k = 0; (p->names != NULL) && (k <= p->hi); k++) {
				(void)printf("%s%s", (k == 0) ? " names=" : ",", p->names[k]);
			}
			(void)printf("\n");
		}
	}
	for (int e = 0; e < (int)FLOW_ERR_COUNT; e++) {
		(void)printf("err %d %s\n", e, flow_err_name((enum flow_err)e));
	}
}

static int report(const struct flow_error *err)
{
	(void)fprintf(stderr, "%s node=%d offset=%u\n", flow_err_name(err->code),
		      (err->node == FLOW_NO_NODE) ? -1 : (int)err->node, err->offset);
	return EXIT_INVALID;
}

static int check_file(const char *file, bool compact, struct flow_set_acc *acc)
{
	struct flow_error err;
	FILE *f = fopen(file, "rb");
	size_t len;
	long n = 0;
	int rc;

	if (f == NULL) {
		(void)fprintf(stderr, "%s: cannot read\n", file);
		return EXIT_USE;
	}
	len = fread(text, 1U, sizeof(text), f);
	rc = ferror(f);
	(void)fclose(f);
	if (compact) {
		n = from_hex(len);
	}
	if ((rc != 0) || (n < 0)) {
		(void)fprintf(stderr, "%s: cannot read\n", file);
		return EXIT_USE;
	}
	if (compact) {
		rc = flow_import_compact(bytes, (size_t)n, &doc, &err);
	} else {
		rc = flow_parse(text, len, &doc, &err);
		rc = (rc == 0) ? flow_validate(&doc, &err) : rc;
	}
	if (rc == 0) {
		rc = flow_set_add(acc, &doc, &err);
	}
	return (rc == 0) ? EXIT_VALID : report(&err);
}

int main(int argc, char **argv)
{
	struct flow_set_acc acc = {0};
	bool compact = false;
	bool canonical = false;
	bool to_compact = false;
	int files = 0;
	size_t len;

	for (int i = 1; i < argc; i++) {
		if (strcmp(argv[i], "--dump-desc") == 0) {
			dump_desc();
			return EXIT_VALID;
		}
		if (strcmp(argv[i], "--compact") == 0) {
			compact = true;
		} else if (strcmp(argv[i], "--canonical") == 0) {
			canonical = true;
		} else if (strcmp(argv[i], "--to-compact") == 0) {
			to_compact = true;
		} else if (argv[i][0] == '-') {
			(void)fprintf(stderr, "unknown option %s\n", argv[i]);
			return EXIT_USE;
		} else {
			int rc = check_file(argv[i], compact, &acc);

			if (rc != EXIT_VALID) {
				return rc;
			}
			files++;
			if (canonical && (flow_export_text(&doc, text, sizeof(text), &len) == 0)) {
				(void)fwrite(text, 1U, len, stdout);
			}
			if (to_compact &&
			    (flow_export_compact(&doc, bytes, sizeof(bytes), &len) == 0)) {
				for (size_t k = 0U; k < len; k++) {
					(void)printf(
					    "%02x%s", bytes[k],
					    (((k % 32U) == 31U) || (k == (len - 1U))) ? "\n" : "");
				}
			}
		}
	}
	if (files == 0) {
		(void)fprintf(stderr, "usage: flow_validate_cli [--compact] "
				      "[--canonical | --to-compact] FILE... | --dump-desc\n");
		return EXIT_USE;
	}
	return EXIT_VALID;
}
