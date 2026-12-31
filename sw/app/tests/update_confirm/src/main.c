/* SPDX-License-Identifier: Apache-2.0 */
/* Plan 40 U4 (TC-029 for SYS-029, TC-104): when a firmware on trial stays, and when it goes back.
 */
#include <zephyr/sys/util.h>
#include <zephyr/ztest.h>

#include "update/update_confirm.h"

#define NEVER 1000000U
#define PASS 10U

/* What happens, in milliseconds after the start. */
struct story {
	uint32_t healthy, gap, gap_len; /* healthy from then on, but not in the gap */
	uint32_t join, leave, port;
	uint32_t writes_fail_until;
	uint32_t want; /* the time of the good confirmation; NEVER: it goes back at 25 s */
};

static void run(const struct story *s, uint32_t start)
{
	struct update_confirm c;
	uint32_t done = NEVER;

	update_confirm_init(&c, true, start);
	for (uint32_t t = 0U; t <= 26000U; t += PASS) {
		bool gap = (t >= s->gap) && (t < (s->gap + s->gap_len));
		const struct confirm_seen seen = {.healthy = (t >= s->healthy) && !gap,
						  .network = (t >= s->join) && (t < s->leave),
						  .port_open = t >= s->port};
		enum confirm_do next = update_confirm_step(&c, &seen, start + t);

		if (done != NEVER) {
			zassert_equal(next, CONFIRM_NOTHING);
		} else if (next == CONFIRM_NOW) {
			bool ok = t >= s->writes_fail_until;

			zassert_true(t < 25000U);
			update_confirm_done(&c, ok, start + t);
			done = ok ? t : NEVER;
		} else {
			zassert_equal(next, (t >= 25000U) ? CONFIRM_RESTART : CONFIRM_WAIT, "%u",
				      t);
		}
	}
	zassert_equal(done, s->want, "%u, not %u", done, s->want);
}

static void tell(struct story s)
{
	run(&s, 40U);
	run(&s, UINT32_MAX - 10000U); /* the clock begins again */
}

#define NO_GAP .gap = NEVER, .gap_len = 0U
#define NO_NET .join = NEVER, .leave = NEVER, .port = NEVER

ZTEST(update_confirm, test_no_trial)
{
	struct update_confirm c;
	const struct confirm_seen bad = {0};

	update_confirm_init(&c, false, 0U);
	zassert_equal(update_confirm_step(&c, &bad, 0U), CONFIRM_NOTHING);
	zassert_equal(update_confirm_step(&c, &bad, 100000U), CONFIRM_NOTHING);
}

ZTEST(update_confirm, test_twenty_seconds)
{
	tell((struct story){.healthy = 0U, NO_GAP, NO_NET, .want = 20000U});
	tell((struct story){.healthy = 3000U, NO_GAP, NO_NET, .want = 23000U});
	tell((struct story){.healthy = 4900U, NO_GAP, NO_NET, .want = 24900U});
	tell((struct story){.healthy = 4990U, NO_GAP, NO_NET, .want = 24990U});
	tell((struct story){.healthy = 5000U, NO_GAP, NO_NET, .want = NEVER});
	tell((struct story){.healthy = NEVER, NO_GAP, NO_NET, .want = NEVER});
}

ZTEST(update_confirm, test_a_gap)
{
	tell((struct story){.gap = 2000U, .gap_len = PASS, NO_NET, .want = 22000U + PASS});
	tell((struct story){.gap = 19990U, .gap_len = PASS, NO_NET, .want = NEVER});
	tell((struct story){.gap = 10000U, .gap_len = 3000U, NO_NET, .want = NEVER});
}

ZTEST(update_confirm, test_the_network)
{
	static const uint32_t joins[] = {1000U, 5000U, 10000U, 19000U, 24000U};

	for (size_t i = 0U; i < ARRAY_SIZE(joins); i++) {
		uint32_t j = joins[i];

		/* the port opens 1 s after the join */
		tell((struct story){NO_GAP, .join = j, .leave = NEVER, .port = j + 1000U,
				    .want = 20000U});
		/* and never: only a join after the confirmation hides that */
		tell((struct story){NO_GAP, .join = j, .leave = NEVER, .port = NEVER,
				    .want = (j < 20000U) ? NEVER : 20000U});
	}
	/* a slow join: the port opens after the 20 s */
	tell(
	    (struct story){NO_GAP, .join = 19500U, .leave = NEVER, .port = 21000U, .want = 21000U});
	tell((struct story){NO_GAP, .join = 19500U, .leave = NEVER, .port = 25000U, .want = NEVER});
	/* it is lost, with a port that never opened */
	tell((struct story){NO_GAP, .join = 5000U, .leave = 22000U, .port = NEVER, .want = 22000U});
}

ZTEST(update_confirm, test_a_write_that_fails)
{
	/* again after each second */
	tell((struct story){NO_GAP, NO_NET, .writes_fail_until = 20010U, .want = 21000U});
	tell((struct story){NO_GAP, NO_NET, .writes_fail_until = 23500U, .want = 24000U});
	tell((struct story){NO_GAP, NO_NET, .writes_fail_until = NEVER, .want = NEVER});
}

ZTEST_SUITE(update_confirm, NULL, NULL, NULL, NULL, NULL);
