/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-381 (SW-026; plan 39 section 4.5): the sockets and the thread of the server with sockets
 * of the test, which can fail and can be slow. The real ones run in sw/app/sim_tests/test_push.py.
 */
#include <errno.h>
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/net/socket.h>
#include <zephyr/ztest.h>

#include "flow_thread.h"
#include "net/identity.h"
#include "net/net_limit.h"
#include "net/net_port.h"
#include "net/net_server.h"
#include "net/push_http.h"
#include "update/update_job.h"

#define TOKEN "0123456789abcdef0123456789abcdef"
#define HEAD "POST " PUSH_PATH " HTTP/1.1\r\nAuthorization: Bearer " TOKEN "\r\n"
#define GOOD HEAD "Content-Length: 19\r\n\r\n{\"state\":\"success\"}"
#define WRONG "GET / HTTP/1.1\r\n\r\n"
#define PAGE "GET /page HTTP/1.1\r\n\r\n"
#define LISTENER 7
#define LOOPBACK 0x7F000001U
#define FIRST_FD 20
#define CONNECTIONS 32U

/* The behaviour of a client, and what the receiver did with it. */
struct client {
	uint8_t from[4];  /* its address; 0: 127.0.0.1 */
	int accept_error; /* not 0: accept fails with it */
	const char *text;
	size_t piece;	  /* bytes for each recv, 0: all */
	uint32_t gap_ms;  /* before each recv gives data */
	bool ends;	  /* closes its side after the text */
	bool chatters;	  /* sends for ever after the text */
	size_t takes;	  /* bytes for each send, 0: all */
	int send_error;	  /* not 0: send fails with it */
	bool no_limit;	  /* setsockopt fails */
	const char *next; /* sent after the first answer */
	uint32_t next_ms; /* that long after it */
	bool again;	  /* and after each other answer */
	size_t at;	  /* bytes that it sent */
	char got[1024];	  /* the answer */
	size_t got_len;
	uint32_t answers; /* calls of send since its last request */
	uint32_t recv_ms; /* the time limits now */
	uint32_t accepted_ms;
	uint32_t closed_ms;
	uint32_t closes;
};
static struct client clients[CONNECTIONS];
static uint32_t added;
static uint32_t accepted;
static uint32_t pushes;
static enum net_mode mode; /* the one that the test asked for */

/* The port has an error, as when the radio stops: poll does not wait then. */
static struct {
	int gives; /* the result of poll; 0: no error */
	int events;
	uint32_t polls;
} broken;
#define BROKEN_POLLS 1000U /* then the error ends, or a loop never ends in the simulation */

K_SEM_DEFINE(waiting, 0, K_SEM_MAX_LIMIT);

static struct {
	int fail_at; /* the n-th call of open_listener fails, 0: none */
	int calls;
	uint32_t closes;
	bool open;
	int suites[3]; /* the TLS cipher suites of the listener */
} opening;

/* ---- the limit of net_limit.c, which has its own suite ---- */

static bool joined;
static bool handshake_limit;
static bool limit_on; /* of the handshake */
static uint32_t limit_ms;

void net_limit_join(size_t index)
{
	zassert_equal(index, NET_LIMIT_SERVER);
	zassert_false(joined);
	joined = true;
}
void net_limit_from_next_read(uint32_t ms)
{
	zassert_equal(ms, 2000U, "SW-026: one client blocks the others");
	handshake_limit = true;
	limit_on = true;
}
void net_limit_off(void) { limit_on = false; }
void net_limit_from_now(uint32_t ms) { limit_ms = ms; }

/* ---- the check of a firmware file ---- */

static uint32_t passes;
static uint32_t parts; /* that the check still needs */

bool update_job_server_pass(void)
{
	passes++;
	if (parts == 0U) {
		return false;
	}
	k_msleep(1);
	parts--;
	return parts > 0U;
}

/* ---- the sockets ---- */

static int step(int good)
{
	opening.calls++;
	if (opening.calls == opening.fail_at) {
		errno = EADDRINUSE;
		return -1;
	}
	return good;
}

int __wrap_z_impl_zsock_socket(int family, int type, int proto)
{
	zassert_equal(family, NET_AF_INET);
	zassert_equal(type, NET_SOCK_STREAM);
	zassert_equal(proto, (mode == NET_LAN) ? NET_IPPROTO_TLS_1_2 : NET_IPPROTO_TCP);
	return step(LISTENER);
}
int __wrap_z_impl_zsock_bind(int fd, const struct net_sockaddr *addr, net_socklen_t len)
{
	const struct net_sockaddr_in *in = (const struct net_sockaddr_in *)addr;

	ARG_UNUSED(len);
	zassert_equal(fd, LISTENER);
	zassert_equal(net_ntohs(in->sin_port),
		      (mode == NET_LAN) ? CONFIG_LUMNAL_PUSH_PORT : CONFIG_LUMNAL_SETUP_PORT);
	zassert_equal(in->sin_addr.s4_addr[0], 127);
	return step(0);
}
int __wrap_z_impl_zsock_listen(int fd, int backlog)
{
	ARG_UNUSED(backlog);
	zassert_equal(fd, LISTENER);
	return step(0);
}
int __wrap_z_impl_zsock_fcntl_impl(int fd, int cmd, int flags)
{
	zassert_equal(fd, LISTENER);
	zassert_equal(cmd, ZVFS_F_SETFL);
	zassert_equal(flags, ZVFS_O_NONBLOCK);
	opening.open = step(0) == 0;
	return opening.open ? 0 : -1;
}
int __wrap_z_impl_zsock_setsockopt(int fd, int level, int name, const void *value,
				   net_socklen_t len)
{
	const struct zsock_timeval *t = value;
	struct client *c;

	if (fd == LISTENER) {
		if ((level == ZSOCK_SOL_TLS) && (name == ZSOCK_TLS_CIPHERSUITE_LIST)) {
			zassert_equal(len, sizeof(opening.suites));
			(void)memcpy(opening.suites, value, len);
		}
		return step(0);
	}
	c = &clients[fd - FIRST_FD];
	if (c->no_limit) {
		errno = EINVAL;
		return -1;
	}
	if (name == ZSOCK_SO_RCVTIMEO) {
		c->recv_ms = (uint32_t)((t->tv_sec * 1000) + (t->tv_usec / 1000));
		zassert_true(c->recv_ms > 0U, "0 means: wait for ever");
		zassert_true(c->recv_ms <= CONFIG_LUMNAL_PUSH_REQUEST_MS);
		zassert_equal(c->recv_ms, limit_ms, "the limit for a client that never stops");
	}
	return 0;
}
int __wrap_z_impl_zvfs_poll(struct zvfs_pollfd *fds, int n, int timeout)
{
	zassert_equal(fds->fd, LISTENER);
	zassert_equal(n, 1);
	zassert_true(opening.open);
	zassert_false(limit_on, "an old limit ends each wait at once");
	if (broken.gives != 0) {
		broken.polls++;
		if (broken.polls < BROKEN_POLLS) {
			fds->revents = (short)broken.events;
			errno = EINVAL;
			return broken.gives;
		}
		broken.gives = 0;
	}
	if (k_sem_take(&waiting, K_MSEC(timeout)) != 0) {
		return 0;
	}
	fds->revents = ZVFS_POLLIN;
	return 1;
}
int __wrap_z_impl_zsock_accept(int fd, struct net_sockaddr *addr, net_socklen_t *len)
{
	struct client *c = &clients[accepted];

	struct net_sockaddr_in *in = (struct net_sockaddr_in *)addr;

	zassert_equal(fd, LISTENER);
	zassert_equal(handshake_limit, mode == NET_LAN, "a limit before each handshake");
	zassert_equal(*len, sizeof(*in));
	in->sin_family = NET_AF_INET;
	(void)memcpy(&in->sin_addr, (c->from[0] != 0U) ? c->from : (uint8_t[]){127U, 0U, 0U, 1U},
		     sizeof(in->sin_addr));
	handshake_limit = false;
	if (broken.gives != 0) {
		errno = EINPROGRESS; /* the ESP32-C3 gave this one (trial-radio-limit.md) */
		return -1;
	}
	accepted++;
	c->accepted_ms = k_uptime_get_32();
	if (c->accept_error != 0) {
		errno = c->accept_error;
		return -1;
	}
	return FIRST_FD + (int)(c - clients);
}
ssize_t __wrap_z_impl_zsock_recvfrom(int fd, void *to, size_t max, int flags,
				     struct net_sockaddr *addr, net_socklen_t *len)
{
	struct client *c = &clients[fd - FIRST_FD];
	size_t n = MIN(strlen(c->text) - c->at, max);

	ARG_UNUSED(flags);
	ARG_UNUSED(addr);
	ARG_UNUSED(len);
	if ((n == 0U) && (c->next != NULL) && (c->answers > 0U)) {
		c->text = c->next;
		c->next = c->again ? c->next : NULL;
		c->at = 0U;
		c->gap_ms = c->next_ms;
		c->answers = 0U;
		n = MIN(strlen(c->text), max);
	}
	if ((n == 0U) && c->ends) {
		return 0;
	}
	if ((n == 0U) && !c->chatters) {
		k_msleep((int32_t)c->recv_ms);
		errno = EAGAIN;
		return -1;
	}
	if (c->gap_ms > c->recv_ms) {
		k_msleep((int32_t)c->recv_ms);
		errno = EAGAIN;
		return -1;
	}
	k_msleep((int32_t)c->gap_ms);
	if (n == 0U) {
		(void)memset(to, 'x', max);
		return (ssize_t)max;
	}
	n = (c->piece > 0U) ? MIN(n, c->piece) : n;
	(void)memcpy(to, &c->text[c->at], n);
	c->at += n;
	return (ssize_t)n;
}
ssize_t __wrap_z_impl_zsock_sendto(int fd, const void *from, size_t n, int flags,
				   const struct net_sockaddr *addr, net_socklen_t len)
{
	struct client *c = &clients[fd - FIRST_FD];

	ARG_UNUSED(flags);
	ARG_UNUSED(addr);
	ARG_UNUSED(len);
	if (c->send_error != 0) {
		errno = c->send_error;
		return -1;
	}
	n = (c->takes > 0U) ? MIN(n, c->takes) : n;
	zassert_true(c->got_len + n < sizeof(c->got));
	(void)memcpy(&c->got[c->got_len], from, n);
	c->got_len += n;
	c->answers++;
	return (ssize_t)n;
}
int __wrap_z_impl_zsock_close(int fd)
{
	if (fd == LISTENER) {
		opening.closes++;
		opening.open = false;
		return 0;
	}
	clients[fd - FIRST_FD].closes++;
	clients[fd - FIRST_FD].closed_ms = k_uptime_get_32();
	return 0;
}

/* ---- the other modules ---- */

static uint32_t thens;
static uint32_t closes_at_then;
static uint32_t then_ms;
static const struct client *asked;
static void after_the_answer(void)
{
	thens++;
	closes_at_then = asked->closes;
	then_ms = k_uptime_get_32();
}

/* A page beside the push, which keeps the connection open. */
static int page_head(void *user, const struct http_head *h, struct http_answer *to)
{
	ARG_UNUSED(user);
	ARG_UNUSED(h);
	ARG_UNUSED(to);
	return 0;
}
static int page_body(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		     struct http_answer *to)
{
	static const uint8_t text[] = "page";
	static char lines[800];

	ARG_UNUSED(user);
	ARG_UNUSED(body);
	ARG_UNUSED(len);
	*to = (struct http_answer){.type = "text/html", .body = text, .len = 4U, .keep = true};
	if (h->query[0] == 't') {
		to->keep = false;
		to->then = after_the_answer;
	}
	if (h->query[0] == 'x') { /* a head that does not fit */
		(void)memset(lines, 'a', sizeof(lines) - 1U);
		to->lines = lines;
	}
	return (h->query[0] == 'e') ? 409 : 200;
}
static const struct http_handler *route(const struct http_head *h)
{
	static const struct http_handler page = {page_head, page_body, 0U, NULL};

	return (strcmp(h->path, "/page") == 0) ? &page : push_http_route(h);
}

int flow_thread_push(const struct push_event *event)
{
	zassert_str_equal(event->state, "success");
	pushes++;
	return 0;
}
const struct identity_public *identity_get(void)
{
	static const struct identity_public id = {.token = TOKEN, .pin = "pin"};

	return &id;
}

/* ---- */

static const struct http_handler *setup_route(const struct http_head *h)
{
	return (h->path[0] == '\0') ? NULL : route(&(struct http_head){.path = "/page"});
}

static void change(enum net_mode to)
{
	mode = to;
	net_server_mode(to, NULL, (to == NET_LAN) ? net_htonl(LOOPBACK) : 0U);
}

static void *setup(void)
{
	static const struct net_routes routes = {route, setup_route};
	size_t size = 0U;

	zassert_not_null(net_server_stack(&size));
	zassert_true(size >= CONFIG_LUMNAL_PUSH_STACK);
	net_server_start(&routes);
	k_msleep(3000);
	zassert_equal(opening.calls, 0, "no port without a network");
	return NULL;
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	change(NET_LAN);
	k_msleep(6000); /* no connection of the test before is open */
	zassert_true(opening.open);
	(void)memset(clients, 0, sizeof(clients));
	added = 0U;
	accepted = 0U;
	pushes = 0U;
}

static struct client *connect_with(struct client c)
{
	struct client *to = &clients[added];

	zassert_true(added < CONNECTIONS);
	*to = c;
	added++;
	k_sem_give(&waiting);
	return to;
}

static uint32_t open_time(const struct client *c)
{
	zassert_equal(c->closes, 1U);
	return c->closed_ms - c->accepted_ms;
}

static void expect_code(const struct client *c, const char *code)
{
	zassert_mem_equal(c->got, "HTTP/1.1 ", 9U);
	zassert_mem_equal(&c->got[9], code, 3U, "%s", c->got);
	zassert_mem_equal(&c->got[c->got_len - 4U], "\r\n\r\n", 4U, "the complete answer");
}

ZTEST(net_server, test_a_correct_message)
{
	struct client *c = connect_with((struct client){.text = GOOD});
	struct client *slow = connect_with((struct client){.text = GOOD, .piece = 1U, .takes = 1U});

	k_msleep(500);
	expect_code(c, "200");
	expect_code(slow, "200");
	zassert_equal(pushes, 2U);
	zassert_true(open_time(c) < 50U, "no wait after a good answer");
}

/* The number of answers in what the client got. */
static uint32_t count(const struct client *c)
{
	uint32_t n = 0U;

	for (const char *at = c->got; (at = strstr(at, "HTTP/1.1 ")) != NULL; at++) {
		n++;
	}
	return n;
}

ZTEST(net_server, test_a_client_that_stops_or_is_slow)
{
	/* silent, one byte in 400 ms, half a request, and gone: one after the other */
	struct client *silent = connect_with((struct client){.text = ""});
	struct client *slow =
	    connect_with((struct client){.text = GOOD, .piece = 1U, .gap_ms = 400U});
	struct client *half = connect_with((struct client){.text = HEAD});
	struct client *gone = connect_with((struct client){.text = HEAD, .ends = true});

	k_msleep(8000);
	zassert_within(open_time(silent), CONFIG_LUMNAL_NET_FIRST_MS, 50U);
	zassert_within(open_time(slow), CONFIG_LUMNAL_PUSH_REQUEST_MS, 50U);
	zassert_within(open_time(half), CONFIG_LUMNAL_PUSH_REQUEST_MS, 50U);
	zassert_true(slow->at > 5U);
	zassert_true(open_time(gone) < 50U);
	zassert_equal(silent->got_len + slow->got_len + half->got_len + gone->got_len, 0U);
	zassert_equal(pushes, 0U);
}

/* Plan 39 section 4.5: a browser sends its requests in one connection. */
ZTEST(net_server, test_more_requests_in_one_connection)
{
	struct client *packet = connect_with((struct client){.text = PAGE PAGE GOOD PAGE});
	struct client *later =
	    connect_with((struct client){.text = PAGE, .next = PAGE, .next_ms = 250U});
	struct client *late;
	struct client *busy;

	k_msleep(1500);
	/* a push ends the connection, and nothing behind it is read */
	zassert_equal(count(packet), 3U);
	zassert_equal(pushes, 1U);
	zassert_true(open_time(packet) < 50U);
	zassert_not_null(strstr(packet->got, "Connection: keep-alive\r\n\r\npage"));
	/* one more in time, and then none */
	zassert_equal(count(later), 2U);
	zassert_within(open_time(later), 250U + CONFIG_LUMNAL_NET_NEXT_MS, 50U);
	/* too late */
	late = connect_with((struct client){
	    .text = PAGE, .next = PAGE, .next_ms = CONFIG_LUMNAL_NET_NEXT_MS + 50U});
	/* a client that never stops: SW-026 holds for the connection, not for each request */
	busy = connect_with(
	    (struct client){.text = PAGE, .next = PAGE, .next_ms = 280U, .again = true});
	k_msleep(5000);
	zassert_equal(count(late), 1U);
	zassert_within(open_time(late), CONFIG_LUMNAL_NET_NEXT_MS, 50U);
	zassert_within(open_time(busy), CONFIG_LUMNAL_PUSH_REQUEST_MS, 50U);
	zassert_true(count(busy) >= 9U);
}

ZTEST(net_server, test_answers_of_a_page)
{
	/* a refusal that keeps the connection */
	struct client *refused =
	    connect_with((struct client){.text = "GET /page?e HTTP/1.1\r\n\r\n" PAGE});
	struct client *large =
	    connect_with((struct client){.text = "GET /page?x HTTP/1.1\r\n\r\n"});

	k_msleep(1000);
	zassert_mem_equal(refused->got, "HTTP/1.1 409", 12U);
	zassert_equal(count(refused), 2U);
	zassert_equal(large->got_len, 0U, "no half of an answer");
	zassert_true(open_time(large) < 50U);
}

/* The client can read the answer before the end, but it cannot keep the connection. */
/* The change of the network breaks the connection, so the answer goes first. */
ZTEST(net_server, test_work_after_the_answer)
{
	struct client *one = connect_with((struct client){.text = "GET /page?t HTTP/1.1\r\n\r\n"});

	asked = one;
	thens = 0U;
	k_msleep(1000);
	zassert_mem_equal(one->got, "HTTP/1.1 200", 12U);
	zassert_equal(thens, 1U);
	zassert_equal(closes_at_then, 1U);
	zassert_within(then_ms - one->closed_ms, 500U, 30U, "the radio needs time to send");
	(void)connect_with((struct client){.text = "GET", .ends = true}); /* no request */
	k_msleep(1000);
	(void)connect_with((struct client){.text = PAGE});
	k_msleep(1000);
	zassert_equal(thens, 1U, "not again");
}

ZTEST(net_server, test_the_end_after_a_refusal)
{
	struct client *silent = connect_with((struct client){.text = WRONG});
	struct client *talks;
	struct client *gone;

	k_msleep(500);
	talks = connect_with((struct client){.text = WRONG, .chatters = true, .gap_ms = 30U});
	gone = connect_with((struct client){.text = WRONG, .ends = true});
	k_msleep(500);
	expect_code(silent, "404");
	expect_code(talks, "404");
	expect_code(gone, "404");
	zassert_within(open_time(silent), 200U, 30U);
	zassert_within(open_time(talks), 230U, 60U);
	zassert_true(open_time(gone) < 50U);
}

ZTEST(net_server, test_an_answer_that_does_not_arrive)
{
	struct client *error = connect_with(
	    (struct client){.text = WRONG, .send_error = ECONNRESET, .chatters = true});

	k_msleep(100);
	zassert_true(open_time(error) < 50U, "no wait for a client that is gone");
}

/* Without a time limit, a call on the socket could wait for ever: so there is no call. */
ZTEST(net_server, test_no_time_limit_no_read)
{
	struct client *c = connect_with((struct client){.text = GOOD, .no_limit = true});

	k_msleep(100);
	zassert_equal(c->at, 0U);
	zassert_true(open_time(c) < 50U);
	zassert_equal(pushes, 0U);
}

/* SW-026, D120: one client at a time; a bad one holds the others for its limit and no longer. */
ZTEST(net_server, test_one_slow_client_and_others)
{
	struct client *slow = connect_with((struct client){.text = HEAD});
	struct client *good[5];

	for (size_t i = 0U; i < ARRAY_SIZE(good); i++) {
		good[i] = connect_with((struct client){.text = GOOD});
	}
	k_msleep(2900);
	zassert_equal(slow->closes, 0U);
	zassert_equal(accepted, 1U);
	k_msleep(600);
	zassert_equal(slow->closes, 1U);
	for (size_t i = 0U; i < ARRAY_SIZE(good); i++) {
		expect_code(good[i], "200");
	}
}

/* No memory or no place for a socket: a wait, or the thread runs all the time. Else no wait. */
ZTEST(net_server, test_errors_of_accept)
{
	static const int faults[] = {EBADF, ENOMEM, ENOBUFS, ENFILE, EMFILE};
	static const int normal[] = {EAGAIN, ECONNABORTED, ECONNRESET, ETIMEDOUT};
	uint32_t begin;
	struct client *c = NULL;

	for (size_t i = 0U; i < ARRAY_SIZE(faults); i++) {
		(void)connect_with((struct client){.accept_error = faults[i]});
		k_msleep(20);
		begin = k_uptime_get_32();
		c = connect_with((struct client){.text = GOOD});
		k_msleep(500);
		expect_code(c, "200");
		zassert_within(c->accepted_ms - begin, 80U, 30U, "error %d", faults[i]);
	}
	for (size_t i = 0U; i < ARRAY_SIZE(normal); i++) {
		(void)connect_with((struct client){.accept_error = normal[i]});
		(void)connect_with((struct client){.accept_error = normal[i]});
		begin = k_uptime_get_32();
		c = connect_with((struct client){.text = GOOD});
		k_msleep(500);
		expect_code(c, "200");
		zassert_true(c->accepted_ms - begin < 30U, "error %d", normal[i]);
	}
}

/* The radio stops while the port is open: the thread must wait, or no other thread runs. Later the port
 * works again, with a new socket. */
ZTEST(net_server, test_an_error_of_the_port)
{
	static const struct {
		int gives;
		int events;
	} errors[] = {{1, ZVFS_POLLERR}, {1, ZVFS_POLLHUP}, {1, ZVFS_POLLNVAL}, {-1, 0}};

	for (size_t i = 0U; i < ARRAY_SIZE(errors); i++) {
		struct client *c;

		opening.closes = 0U;
		broken.polls = 0U;
		broken.events = errors[i].events;
		broken.gives = errors[i].gives;
		k_msleep(2000);
		zassert_between_inclusive(broken.polls, 5U, 21U, "error %zu: %u polls in 2 s", i,
					  broken.polls);
		zassert_equal(opening.closes, broken.polls, "a new socket after each error");
		broken.gives = 0;
		k_msleep(500);
		zassert_true(opening.open);
		c = connect_with((struct client){.text = GOOD});
		k_msleep(500);
		expect_code(c, "200");
	}
}

/* For the log lines: at most one in 10 s, also behind each other and after a long time. */
ZTEST(net_server, test_many_refusals)
{
	for (uint32_t i = 0U; i < 3U; i++) {
		(void)connect_with((struct client){.text = WRONG, .ends = true});
		(void)connect_with((struct client){.text = WRONG, .ends = true});
		k_msleep(11000);
	}
	zassert_equal(accepted, 6U);
}

/* Each call can fail: the socket goes away, and the worker tries it again after a second. */
static void expect_port(enum net_mode to, int calls)
{
	for (int i = 1; i <= calls; i++) {
		change(NET_OFF);
		k_msleep(300);
		zassert_false(opening.open);
		opening.closes = 0U;
		opening.calls = 0;
		opening.fail_at = i;
		change(to);
		k_msleep(500);
		zassert_false(opening.open, "call %d", i);
		zassert_equal(opening.calls, i);
		zassert_equal(opening.closes, (i == 1) ? 0U : 1U, "call %d", i);
		k_msleep(700);
		zassert_true(opening.open, "it tries again");
		zassert_equal(opening.calls, i + calls);
	}
}

ZTEST(net_server, test_the_port)
{
	/* socket, three options, bind, listen and fcntl */
	expect_port(NET_LAN, 7);
	/* TC-400: AES-256 first, and TLS 1.3 has only AES-256 */
	zassert_equal(opening.suites[0], 0x1302, "TLS_AES_256_GCM_SHA384");
	zassert_equal(opening.suites[1], 0xC02C, "ECDHE-ECDSA-AES256-GCM-SHA384");
	zassert_equal(opening.suites[2], 0xC02B, "ECDHE-ECDSA-AES128-GCM-SHA256");
	/* socket, one option, bind, listen and fcntl */
	expect_port(NET_SETUP, 5);
	/* the error stays */
	opening.closes = 0U;
	change(NET_OFF);
	k_msleep(300);
	opening.calls = 0;
	opening.fail_at = 1;
	change(NET_LAN);
	zassert_equal(net_server_port(), NET_PORT_CLOSED);
	for (uint32_t i = 0U; i < 3U; i++) {
		k_msleep((i == 0U) ? 100 : 1000);
		zassert_equal(opening.calls, 1);
		zassert_false(opening.open);
		opening.calls = 0;
	}
}

ZTEST(net_server, test_the_same_mode_again)
{
	opening.closes = 0U;
	change(NET_LAN);
	k_msleep(500);
	zassert_equal(opening.closes, 0U, "the port stays open");
	net_server_mode(NET_LAN, NULL, net_htonl(LOOPBACK + 1U)); /* another address */
	k_msleep(500);
	zassert_equal(opening.closes, 1U);
	zassert_true(opening.open);
}

/* Plan 40 section 4.4: what a firmware on trial sees. */
ZTEST(net_server, test_the_state_of_the_port)
{
	zassert_equal(net_server_port(), NET_PORT_OPEN);
	change(NET_OFF);
	zassert_equal(net_server_port(), NET_PORT_NONE);
	k_msleep(500);
	change(NET_LAN);
	zassert_equal(net_server_port(), NET_PORT_CLOSED, "the server did not run yet");
	k_msleep(500);
	zassert_equal(net_server_port(), NET_PORT_OPEN);
	net_server_mode(NET_LAN, NULL, net_htonl(LOOPBACK + 1U));
	zassert_equal(net_server_port(), NET_PORT_CLOSED, "the old address");
	change(NET_SETUP);
	k_msleep(500);
	zassert_equal(net_server_port(), NET_PORT_NONE);
}

ZTEST(net_server, test_a_change_waits_for_the_connection)
{
	struct client *slow = connect_with((struct client){.text = HEAD});

	opening.closes = 0U;
	k_msleep(500);
	change(NET_OFF);
	k_msleep(2300);
	zassert_equal(slow->closes, 0U);
	zassert_equal(opening.closes, 0U);
	k_msleep(500);
	zassert_equal(slow->closes, 1U);
	zassert_false(opening.open);
}

/* Plan 40 section 4.3: no wait for a client between two parts of a check, with a port and without.
 */
ZTEST(net_server, test_the_check_of_a_file)
{
	struct client *c;
	uint32_t start;

	passes = 0U;
	k_msleep(1000);
	zassert_between_inclusive(passes, 4U, 6U, "each 200 ms: %u", passes);
	start = k_uptime_get_32();
	parts = 100U;
	while (parts > 0U) {
		k_msleep(1);
	}
	zassert_true((k_uptime_get_32() - start) < 2500U, "%u ms", k_uptime_get_32() - start);
	parts = 100U;
	c = connect_with((struct client){.text = GOOD});
	k_msleep(500);
	zassert_equal(pushes, 1U, "a message during the check");
	zassert_equal(c->closes, 1U);
	change(NET_OFF);
	k_msleep(1500);
	parts = 100U;
	k_msleep(3500);
	zassert_equal(parts, 0U);
}

/* Plan 39 section 4.5: only a client of the setup network, and another set of pages. */
ZTEST(net_server, test_the_setup_network)
{
	struct client *member;
	struct client *stranger;
	struct client *silent;

	change(NET_SETUP);
	k_msleep(500);
	zassert_true(opening.open);
	stranger = connect_with((struct client){.text = PAGE, .from = {10U, 0U, 0U, 9U}});
	member = connect_with((struct client){.text = "GET /any HTTP/1.1\r\n\r\n"});
	silent = connect_with((struct client){.text = ""});
	k_msleep(2000);
	zassert_mem_equal(member->got, "HTTP/1.1 200", 12U);
	zassert_equal(stranger->at, 0U, "nothing is read");
	zassert_equal(stranger->got_len, 0U);
	zassert_equal(stranger->closes, 1U);
	zassert_within(open_time(silent), CONFIG_LUMNAL_NET_FIRST_MS, 50U);
}

ZTEST_SUITE(net_server, NULL, setup, before, NULL, NULL);
