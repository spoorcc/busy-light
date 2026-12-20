/* SPDX-License-Identifier: Apache-2.0 */
/* Mappers of the status core, see status_mapper.h (ADR-0005 items 4 to 6). Pure C. */
#include "adapters/status_mapper.h"

#include <errno.h>
#include <string.h>

#define LEVEL_SCALE 1000LL /* tenths of a percent: 1000 is 100 % */

static bool same_value(const struct status_value *a, const struct status_value *b)
{
	if (a->type != b->type) {
		return false;
	}
	switch (a->type) {
	case STATUS_VALUE_TEXT:
		return (a->text_len == b->text_len) && (memcmp(a->text, b->text, a->text_len) == 0);
	case STATUS_VALUE_NUMBER:
		return a->micro == b->micro;
	case STATUS_VALUE_BOOL:
		return a->boolean == b->boolean;
	case STATUS_VALUE_NULL:
		return true;
	default:
		return false;
	}
}

static int check_row_text(const struct status_value *m)
{
	return ((m->type == STATUS_VALUE_TEXT) && (m->text_len > STATUS_JSON_MAX_TEXT)) ? -EMSGSIZE : 0;
}

int status_table_check(const struct status_table *t)
{
	int rc;

	if (t == NULL) {
		return -EINVAL;
	}
	if (t->nrows > STATUS_TABLE_MAX_ROWS) {
		return -EMSGSIZE;
	}
	rc = status_json_check_pointer(t->pointer);
	if (rc != 0) {
		return rc;
	}
	for (size_t i = 0U; i < t->nrows; i++) {
		rc = check_row_text(&t->rows[i].match);
		if (rc != 0) {
			return rc;
		}
	}
	return 0;
}

int status_level_check(const struct status_level *l)
{
	if (l == NULL) {
		return -EINVAL;
	}
	if (l->min_micro == l->max_micro) {
		return -EINVAL;
	}
	return status_json_check_pointer(l->pointer);
}

int status_map_table(const struct status_table *t, const char *text, size_t len, enum status_state *out)
{
	struct status_value v;
	int rc;

	if ((t == NULL) || (out == NULL) || (status_table_check(t) != 0)) {
		return -EINVAL;
	}
	rc = status_json_extract(text, len, t->pointer, &v);
	if (rc != 0) {
		return rc;
	}
	for (size_t i = 0U; i < t->nrows; i++) {
		if (same_value(&v, &t->rows[i].match)) {
			*out = t->rows[i].state;
			return 0;
		}
	}
	return -ENOENT;
}

int status_map_level(const struct status_level *l, const char *text, size_t len, uint16_t *permille)
{
	struct status_value v;
	int64_t num;
	int64_t den;
	int64_t r;
	int rc;

	if ((l == NULL) || (permille == NULL) || (status_level_check(l) != 0)) {
		return -EINVAL;
	}
	rc = status_json_extract(text, len, l->pointer, &v);
	if (rc != 0) {
		return rc;
	}
	if (v.type != STATUS_VALUE_NUMBER) {
		return -EINVAL;
	}
	/* (value - min) / (max - min), in tenths of a percent; C division truncates toward zero */
	num = (v.micro - l->min_micro) * LEVEL_SCALE;
	den = l->max_micro - l->min_micro;
	r = num / den;
	if (r < 0) {
		r = 0;
	}
	if (r > LEVEL_SCALE) {
		r = LEVEL_SCALE;
	}
	*permille = (uint16_t)r;
	return 0;
}

int status_map_jenkins(const char *text, size_t len, enum status_state *out)
{
	struct status_value building;
	struct status_value result;
	int rc;

	if ((text == NULL) || (out == NULL)) {
		return -EINVAL;
	}
	rc = status_json_extract(text, len, "/building", &building);
	if (rc == -ENOENT) {
		return -EINVAL; /* the preset needs the field */
	}
	if (rc != 0) {
		return rc;
	}
	if (building.type != STATUS_VALUE_BOOL) {
		return -EINVAL;
	}
	if (building.boolean) {
		*out = STATUS_RUNNING;
		return 0;
	}

	rc = status_json_extract(text, len, "/result", &result);
	if (rc == -ENOENT) {
		return -ENOENT; /* a null or missing result is not in the preset */
	}
	if (rc != 0) {
		return rc;
	}
	if (result.type != STATUS_VALUE_TEXT) {
		return -ENOENT;
	}
	if ((result.text_len == 7U) && (memcmp(result.text, "SUCCESS", 7U) == 0)) {
		*out = STATUS_SUCCESS;
	} else if ((result.text_len == 8U) && (memcmp(result.text, "UNSTABLE", 8U) == 0)) {
		*out = STATUS_UNSTABLE;
	} else if ((result.text_len == 7U) && (memcmp(result.text, "FAILURE", 7U) == 0)) {
		*out = STATUS_FAILED;
	} else if ((result.text_len == 7U) && (memcmp(result.text, "ABORTED", 7U) == 0)) {
		*out = STATUS_ABORTED;
	} else {
		return -ENOENT;
	}
	return 0;
}
