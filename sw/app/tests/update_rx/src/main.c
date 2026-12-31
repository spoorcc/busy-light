/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Plan 40 U3 (TC-401 for SW-039, TC-402 for SW-040, TC-372 for SW-024): each request in each state,
 * other sessions, positions, sizes and time limits, with a false flash that records its calls.
 */
#include <errno.h>
#include <string.h>

#include <zephyr/sys/util.h>
#include <zephyr/ztest.h>

#include "update/update_rx.h"

#define ROOM 20000U

static struct {
	uint32_t opens, writes, marks;
	uint32_t bytes;
	uint32_t lasts; /* writes with the end of the file */
	uint8_t data[ROOM];
	int open_rc, write_rc, mark_rc;
	bool way_back;
} f;

static struct update_rx u;
static const uint8_t mine[UPDATE_SESSION_LEN] = {1, 2, 3, [15] = 9};
static const uint8_t other[UPDATE_SESSION_LEN] = {1, 2, 3, [15] = 8};
static const uint8_t zero[UPDATE_SESSION_LEN];
static uint8_t file[ROOM + 1U] = {0x3D, 0xB8, 0xF3, 0x96};
static int64_t now;

static int f_open(void *user)
{
	ARG_UNUSED(user);
	f.opens++;
	f.bytes = 0U;
	return f.open_rc;
}
static int f_write(void *user, const uint8_t *data, size_t len, bool last)
{
	ARG_UNUSED(user);
	zassert_true(f.opens > 0U, "no erase before the light");
	zassert_true((f.bytes + len) <= ROOM);
	(void)memcpy(&f.data[f.bytes], data, len);
	f.bytes += len;
	f.writes++;
	f.lasts += last ? 1U : 0U;
	return f.write_rc;
}
static int f_mark(void *user)
{
	ARG_UNUSED(user);
	f.marks++;
	return f.mark_rc;
}
static bool f_way_back(void *user)
{
	ARG_UNUSED(user);
	return f.way_back;
}
static const struct update_flash flash = {
    .open = f_open, .write = f_write, .mark = f_mark, .way_back = f_way_back, .max = ROOM};

static void before(void *unused)
{
	ARG_UNUSED(unused);
	(void)memset(&f, 0, sizeof(f));
	for (size_t i = 4U; i < sizeof(file); i++) {
		file[i] = (uint8_t)(i * 31U);
	}
	now = 7000;
	update_rx_init(&u, &flash);
}

static int piece(uint32_t at, size_t len)
{
	return update_rx_piece(&u, now, mine, at, &file[at], len);
}

/* An upload of `size` bytes in this state. */
static void go_to(enum update_state state, uint32_t size)
{
	before(NULL);
	if (state >= UPDATE_WAIT_LIGHT) {
		zassert_ok(update_rx_begin(&u, now, mine, size));
	}
	if (state >= UPDATE_RECEIVE) {
		zassert_ok(update_rx_light(&u, now));
	}
	if (state >= UPDATE_CHECK) {
		for (uint32_t at = 0U; at < size; at += UPDATE_PIECE_MAX) {
			zassert_ok(piece(at, MIN(UPDATE_PIECE_MAX, size - at)));
		}
		zassert_ok(update_rx_end(&u, mine));
	}
	if (state >= UPDATE_RESTART) {
		zassert_ok(update_rx_checked(&u, 0));
	}
	zassert_equal(u.info.state, state);
}

static void expect_ended(int error)
{
	zassert_equal(u.info.state, UPDATE_NONE);
	zassert_equal(u.info.error, error, "%d", u.info.error);
	zassert_equal(u.info.next, 0U);
	zassert_equal(f.marks, 0U, "the bootloader ignores the slot");
	zassert_mem_equal(u.session, zero, sizeof(zero));
}

ZTEST(update_rx, test_an_upload)
{
	const uint32_t sizes[] = {32U, 33U, 4095U, 4096U, 4097U, 8192U, ROOM};

	for (size_t i = 0U; i < ARRAY_SIZE(sizes); i++) {
		go_to(UPDATE_WAIT_LIGHT, sizes[i]);
		zassert_equal(f.opens, 0U, "no erase before the ring shows the update");
		go_to(UPDATE_RECEIVE, sizes[i]);
		zassert_equal(f.opens, 1U);
		zassert_equal(u.info.size, sizes[i]);
		go_to(UPDATE_CHECK, sizes[i]);
		zassert_equal(f.bytes, sizes[i]);
		zassert_mem_equal(f.data, file, sizes[i]);
		zassert_equal(f.lasts, 1U);
		zassert_equal(f.marks, 0U, "no mark before the checks");
		go_to(UPDATE_RESTART, sizes[i]);
		zassert_equal(f.marks, 1U);
		zassert_equal(u.info.error, 0);
	}
}

/* What each request gives in each state. */
ZTEST(update_rx, test_each_request_in_each_state)
{
	for (int s = UPDATE_NONE; s <= UPDATE_RESTART; s++) {
		enum update_state state = (enum update_state)s;
		bool receive = state == UPDATE_RECEIVE;
		bool wait = state == UPDATE_WAIT_LIGHT;

		go_to(state, 5000U);
		zassert_equal(update_rx_begin(&u, now, mine, 100U),
			      (state == UPDATE_NONE) ? 0 : -EBUSY);
		go_to(state, 5000U);
		zassert_equal(update_rx_light(&u, now), wait ? 0 : -EBUSY);
		go_to(state, 5000U);
		zassert_equal(piece(0U, 4096U), receive ? 0 : -EBUSY);
		go_to(state, 5000U);
		zassert_equal(update_rx_end(&u, mine), receive ? -EINVAL : -EBUSY);
		zassert_equal(u.info.state, state);
		go_to(state, 5000U);
		zassert_equal(update_rx_checked(&u, 0), (state == UPDATE_CHECK) ? 0 : -EBUSY);
		go_to(state, 5000U);
		zassert_equal(update_rx_cancel(&u, mine), (receive || wait) ? 0 : -EBUSY);
		zassert_equal(u.info.state, (receive || wait) ? UPDATE_NONE : state);
		if (receive || wait) {
			expect_ended(-ECANCELED);
		}
	}
}

ZTEST(update_rx, test_another_session)
{
	for (int s = UPDATE_WAIT_LIGHT; s <= UPDATE_RESTART; s++) {
		struct update_rx same;
		uint32_t writes;

		go_to((enum update_state)s, 5000U);
		same = u;
		writes = f.writes;
		zassert_equal(update_rx_piece(&u, now, other, 0U, file, 4096U),
			      (s == UPDATE_RECEIVE) ? -EPERM : -EBUSY);
		zassert_equal(update_rx_end(&u, other), (s == UPDATE_RECEIVE) ? -EPERM : -EBUSY);
		zassert_equal(update_rx_cancel(&u, other), (s <= UPDATE_RECEIVE) ? -EPERM : -EBUSY);
		update_rx_session_gone(&u, other);
		zassert_mem_equal(&u, &same, sizeof(u), "the upload goes on");
		zassert_equal(f.writes, writes);
	}
}

ZTEST(update_rx, test_the_session_ends)
{
	for (int s = UPDATE_WAIT_LIGHT; s <= UPDATE_CHECK; s++) {
		go_to((enum update_state)s, 5000U);
		update_rx_session_gone(&u, mine);
		expect_ended(-ECONNRESET);
	}
	go_to(UPDATE_RESTART, 5000U);
	update_rx_session_gone(&u, mine);
	update_rx_stop(&u, -EIO);
	update_rx_step(&u, now + (2 * UPDATE_TOTAL_MS));
	zassert_equal(u.info.state, UPDATE_RESTART, "the mark is set");
	/* no upload: nothing to end, and the last error stays */
	go_to(UPDATE_NONE, 0U);
	u.info.error = -EBADMSG;
	update_rx_session_gone(&u, zero);
	zassert_equal(u.info.error, -EBADMSG);
}

ZTEST(update_rx, test_sizes_of_a_file)
{
	zassert_equal(update_rx_begin(&u, now, mine, ROOM + 1U), -EFBIG);
	expect_ended(-EFBIG);
	zassert_equal(update_rx_begin(&u, now, mine, UINT32_MAX), -EFBIG);
	for (uint32_t size = 0U; size < 32U; size++) {
		zassert_equal(update_rx_begin(&u, now, mine, size), -ENOEXEC);
	}
	expect_ended(-ENOEXEC);
	zassert_ok(update_rx_begin(&u, now, mine, ROOM));
	zassert_equal(u.info.error, 0, "a new upload");
	before(NULL);
	f.way_back = true;
	zassert_equal(update_rx_begin(&u, now, mine, 5000U), -EBUSY, "it runs on trial");
	zassert_equal(u.info.error, 0);
}

ZTEST(update_rx, test_positions_and_lengths)
{
	go_to(UPDATE_RECEIVE, 9000U);
	zassert_equal(piece(0U, 0U), -EINVAL);
	zassert_equal(piece(0U, 4097U), -EINVAL);
	zassert_equal(piece(1U, 100U), -EINVAL);
	zassert_equal(f.writes, 0U);
	zassert_ok(piece(0U, 4096U));
	zassert_equal(u.info.next, 4096U);
	zassert_ok(piece(0U, 4096U), "the last one again");
	zassert_equal(f.writes, 1U, "not written again");
	zassert_equal(piece(0U, 4095U), -EINVAL, "another length");
	zassert_equal(piece(4095U, 10U), -EINVAL);
	zassert_equal(piece(4097U, 10U), -EINVAL);
	zassert_equal(update_rx_piece(&u, now, mine, UINT32_MAX, file, 2U), -EINVAL);
	zassert_ok(piece(4096U, 1U), "a short one");
	zassert_ok(piece(4096U, 1U));
	zassert_equal(piece(0U, 4096U), -EINVAL, "only the last one");
	zassert_ok(piece(4097U, 4096U));
	zassert_equal(update_rx_end(&u, mine), -EINVAL, "not complete");
	zassert_equal(piece(8193U, 808U), -EINVAL, "behind the end");
	zassert_equal(f.lasts, 0U);
	zassert_ok(piece(8193U, 807U));
	zassert_equal(f.lasts, 1U);
	zassert_equal(piece(9000U, 1U), -EINVAL);
	zassert_ok(piece(8193U, 807U));
	zassert_equal(f.bytes, 9000U);
	zassert_ok(update_rx_end(&u, mine));
	zassert_mem_equal(f.data, file, 9000U);
}

ZTEST(update_rx, test_a_file_that_is_no_firmware)
{
	for (size_t i = 0U; i < 4U; i++) {
		go_to(UPDATE_RECEIVE, 5000U);
		file[i] ^= 1U;
		zassert_equal(piece(0U, 4096U), -ENOEXEC);
		file[i] ^= 1U;
		expect_ended(-ENOEXEC);
		zassert_equal(f.writes, 0U);
	}
	go_to(UPDATE_RECEIVE, 5000U);
	zassert_equal(piece(0U, 31U), -ENOEXEC, "the header is in one piece");
	expect_ended(-ENOEXEC);
}

ZTEST(update_rx, test_faults)
{
	go_to(UPDATE_WAIT_LIGHT, 5000U);
	f.open_rc = -EINVAL;
	zassert_equal(update_rx_light(&u, now), -EIO);
	expect_ended(-EIO);
	go_to(UPDATE_RECEIVE, 5000U);
	f.write_rc = -EINVAL;
	zassert_equal(piece(0U, 4096U), -EIO);
	expect_ended(-EIO);
	go_to(UPDATE_CHECK, 5000U);
	zassert_equal(update_rx_checked(&u, -EACCES), -EACCES);
	expect_ended(-EACCES);
	go_to(UPDATE_CHECK, 5000U);
	f.mark_rc = -EINVAL;
	zassert_equal(update_rx_checked(&u, 0), -EIO);
	f.marks = 0U;
	expect_ended(-EIO);
}

ZTEST(update_rx, test_the_time_limits)
{
	go_to(UPDATE_WAIT_LIGHT, 5000U);
	update_rx_step(&u, now + 4999);
	zassert_equal(u.info.state, UPDATE_WAIT_LIGHT);
	update_rx_step(&u, now + 5000);
	expect_ended(-ETIME);
	zassert_equal(f.opens, 0U);

	/* a piece each 59.999 s, also the same one again, to the end of the total time */
	go_to(UPDATE_RECEIVE, 5000U);
	for (int i = 0; i < 10; i++) {
		now += 59999;
		update_rx_step(&u, now);
		zassert_equal(u.info.state, UPDATE_RECEIVE);
		zassert_ok(piece(0U, 100U));
	}
	update_rx_step(&u, now + 9);
	zassert_equal(u.info.state, UPDATE_RECEIVE, "599.999 s");
	update_rx_step(&u, now + 10);
	expect_ended(-ETIMEDOUT);

	go_to(UPDATE_RECEIVE, 5000U);
	now += 1000;
	zassert_ok(piece(0U, 100U));
	update_rx_step(&u, now + 59999);
	zassert_equal(u.info.state, UPDATE_RECEIVE);
	update_rx_step(&u, now + 60000);
	expect_ended(-ETIMEDOUT);

	go_to(UPDATE_CHECK, 5000U);
	update_rx_step(&u, now + 599999);
	zassert_equal(u.info.state, UPDATE_CHECK);
	update_rx_step(&u, now + 600000);
	expect_ended(-ETIMEDOUT);

	go_to(UPDATE_NONE, 0U);
	update_rx_step(&u, now + (2 * UPDATE_TOTAL_MS));
	zassert_equal(u.info.error, 0);
}

ZTEST_SUITE(update_rx, NULL, NULL, before, NULL, NULL);
