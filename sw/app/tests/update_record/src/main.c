/* SPDX-License-Identifier: Apache-2.0 */
/* Plan 40 U5 (TC-405 for SW-043): each row of the table in section 4.5. */
#include <errno.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "update/update_record.h"

static const uint8_t old[IMAGE_HASH_LEN] = {1, 2, 3, 4, 5, 6, 7, 8, 9};
static const uint8_t new[IMAGE_HASH_LEN] = {1, 2, 3, 4, 5, 6, 7, 9, 9};
static const uint8_t usb[IMAGE_HASH_LEN] = {1, 2, 3, 4, 5, 6, 7, 7, 9};

static struct update_record make(enum update_result result)
{
	struct update_record r = {.result = (uint8_t)result, .reason = REASON_NOT_HEALTHY};

	(void)memcpy(r.from, old, sizeof(r.from));
	(void)memcpy(r.to, new, sizeof(r.to));
	return r;
}

ZTEST(update_record, test_the_bytes)
{
	static const uint8_t want[UPDATE_RECORD_LEN] = {3, 1, 0, 0, 1, 2, 3, 4, 5, 6,
							7, 8, 1, 2, 3, 4, 5, 6, 7, 9};
	struct update_record r = make(RESULT_BACK);
	struct update_record back;
	uint8_t data[UPDATE_RECORD_LEN + 1U] = {0};

	update_record_write(&r, data);
	zassert_mem_equal(data, want, sizeof(want));
	zassert_ok(update_record_read(data, UPDATE_RECORD_LEN, &back));
	zassert_mem_equal(&back, &r, sizeof(r));
	for (size_t len = 0U; len <= sizeof(data); len++) {
		if (len != UPDATE_RECORD_LEN) {
			back = r;
			zassert_equal(update_record_read(data, len, &back), -EBADMSG);
			zassert_equal(back.result, RESULT_NONE);
		}
	}
	for (int result = 0; result < 256; result++) {
		data[0] = (uint8_t)result;
		zassert_equal(update_record_read(data, UPDATE_RECORD_LEN, &back),
			      ((result >= 1) && (result <= 3)) ? 0 : -EBADMSG);
	}
}

ZTEST(update_record, test_the_result_of_a_trial)
{
	static const struct {
		enum update_result before;
		const uint8_t *running;
		bool confirmed, changed;
		enum update_result after;
	} all[] = {{RESULT_TRIED, new, false, false, RESULT_TRIED},
		   {RESULT_TRIED, new, true, true, RESULT_OK},
		   {RESULT_TRIED, old, true, true, RESULT_BACK},
		   {RESULT_TRIED, usb, true, true, RESULT_NONE},
		   {RESULT_OK, new, true, false, RESULT_OK},
		   {RESULT_OK, old, true, false, RESULT_OK},
		   {RESULT_BACK, old, true, false, RESULT_BACK},
		   {RESULT_BACK, new, true, false, RESULT_BACK},
		   {RESULT_NONE, new, true, false, RESULT_NONE}};

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		struct update_record r = make(all[i].before);

		zassert_equal(update_record_look(&r, all[i].running, all[i].confirmed),
			      all[i].changed, "row %zu", i);
		zassert_equal(r.result, all[i].after, "row %zu", i);
		zassert_false(update_record_look(&r, all[i].running, all[i].confirmed),
			      "one event only");
		zassert_equal(r.reason, (r.result == RESULT_NONE) && all[i].changed
					    ? REASON_NOT_KNOWN
					    : REASON_NOT_HEALTHY);
	}
}

ZTEST_SUITE(update_record, NULL, NULL, NULL, NULL, NULL);
