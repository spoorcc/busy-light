/* SPDX-License-Identifier: Apache-2.0 */
/* See captive_dns.h. The format is that of RFC 1035 section 4. */
#include "captive_dns.h"

#include "flow/flow_types.h"

#define HEAD_LEN 12U
#define ANSWER_LEN 16U
#define NAME_MAX_LEN 255U
#define LABEL_MAX 63U
#define TYPE_A 1U
#define CLASS_IN 1U

/* The bytes of the name with its end, or 0: wrong, or not complete. No compression: a question has
 * nothing before it to point to. */
static size_t name_len(const uint8_t *from, size_t len)
{
	size_t at = 0U;

	while ((at < len) && (at < NAME_MAX_LEN)) {
		if (from[at] == 0U) {
			return at + 1U;
		}
		if (from[at] > LABEL_MAX) {
			return 0U;
		}
		at += (size_t)from[at] + 1U;
	}
	return 0U;
}

static uint32_t two(const uint8_t *from) { return ((uint32_t)from[0] << 8U) | from[1]; }

size_t captive_dns_answer(uint32_t address, uint8_t packet[CAPTIVE_DNS_MAX], size_t len)
{
	/* a pointer to the name of the question, A, IN, 0 s to keep it, 4 bytes */
	static const uint8_t record[ANSWER_LEN - 4U] = {0xC0U, HEAD_LEN, 0U, TYPE_A, 0U, CLASS_IN,
							0U,    0U,	 0U, 0U,     0U, 4U};
	size_t name;
	size_t end;
	bool known;

	/* only a question (bit 7) of the standard kind (bits 3 to 6), and one of them */
	if ((len < HEAD_LEN) || ((packet[2] & 0xF8U) != 0U) || (two(&packet[4]) != 1U)) {
		return 0U;
	}
	name = name_len(&packet[HEAD_LEN], len - HEAD_LEN);
	end = HEAD_LEN + name + 4U;
	if ((name == 0U) || (end > len)) {
		return 0U;
	}
	known = (two(&packet[end - 4U]) == TYPE_A) && (two(&packet[end - 2U]) == CLASS_IN);
	packet[2] = (uint8_t)(0x84U | (packet[2] & 1U)); /* an answer from the source */
	packet[3] = 0U;
	flow_clear(&packet[6], 6U);
	if (!known) {
		return end; /* what follows the question goes away */
	}
	packet[7] = 1U;
	flow_copy(&packet[end], sizeof(record), record);
	flow_copy(&packet[end + sizeof(record)], sizeof(address), &address);
	return end + ANSWER_LEN;
}
