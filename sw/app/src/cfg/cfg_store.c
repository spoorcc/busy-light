/* SPDX-License-Identifier: Apache-2.0 */
/* The rule numbers are those of plan 33, section 4.2. */
#include "cfg_store.h"

#include <errno.h>

#include "crc32.h"

#define MAGIC 0x314E4D4CU /* "LMN1" */
#define FORMAT 1U
#define FLAG_WIPE 1U
#define SEQUENCE_MAX 0xF0000000U
#define READS 3U			     /* rule 4 */
#define SEQUENCE_UNKNOWN (SEQUENCE_MAX / 2U) /* above each number that a device reaches */
#define CANDIDATES 4U			     /* rule 7 */
#define DAMAGED_SKIP 16U		     /* rule 5 */
#define NUMBER_WINDOW 4096U
#define CRC_SIZE 4U
#define HEAD_SIZE 12U
#define WORD_SIZE 4U

/* The words at the start of a part of CFG_ALIGN bytes; the other bytes are 0xFF. */
static const uint8_t ready[WORD_SIZE] = {'L', 'M', 'N',
					 'E'}; /* the sector was erased and checked */
static const uint8_t begin[WORD_SIZE] = {'L', 'M', 'N', 'S'}; /* before the image */
static const uint8_t done[WORD_SIZE] = {'L', 'M', 'N', 'C'};  /* behind it, after its check */

struct image {
	uint32_t sequence; /* 0: none */
	uint16_t offset;   /* in the sector */
	uint16_t len;
	uint8_t sector;
	uint8_t format;
	uint8_t flags;
};

struct scan {
	struct image candidate[CANDIDATES];   /* settings of format 1, highest number first */
	struct image wipe;		      /* highest number with the flag; the wipe line */
	struct image solid;		      /* highest number that was checked before a cut */
	uint32_t highest;		      /* number, all images */
	uint32_t newest_ours[CFG_SECTORS];    /* highest number of settings of format 1 */
	uint32_t newest_foreign[CFG_SECTORS]; /* the same for the other formats */
	uint16_t end[CFG_SECTORS];	      /* CFG_SECTOR_SIZE: damaged */
	uint8_t damaged;
};

static uint32_t get_u32(const uint8_t *p)
{
	return p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void put_u32(uint8_t *p, uint32_t v)
{
	for (uint32_t i = 0U; i < 4U; i++) {
		p[i] = (uint8_t)((v >> (8U * i)) & 0xFFU);
	}
}

static uint8_t bit(uint32_t sector) { return (uint8_t)(1U << sector); }

static uint32_t count(uint8_t bits)
{
	uint32_t n = 0U;

	for (uint32_t i = 0U; i < CFG_SECTORS; i++) {
		n += ((uint32_t)bits >> i) & 1U;
	}
	return n;
}

static size_t image_size(size_t len)
{
	return (len + HEAD_SIZE + CRC_SIZE + (CFG_ALIGN - 1U)) & ~(size_t)(CFG_ALIGN - 1U);
}

static size_t slot_size(size_t len) { return image_size(len) + (2U * (size_t)CFG_ALIGN); }

static uint32_t address(uint32_t sector, uint32_t offset)
{
	return (sector * CFG_SECTOR_SIZE) + offset;
}

static int flash_read(const struct cfg_flash *f, uint32_t at, void *to, size_t len)
{
	int err = f->read(f->user, at, to, len);

	for (uint32_t i = 1U; (i < READS) && (err != 0); i++) {
		err = f->read(f->user, at, to, len);
	}
	return (err == 0) ? 0 : -EIO;
}

static void put_head(uint8_t *p, const struct image *im)
{
	put_u32(p, MAGIC);
	put_u32(&p[4], im->sequence);
	p[8] = (uint8_t)(im->len & 0xFFU);
	p[9] = (uint8_t)(im->len >> 8);
	p[10] = im->format;
	p[11] = im->flags;
}

/* Continues the CRC over `len` bytes of the flash, in pieces. */
static int read_crc(const struct cfg_flash *f, uint32_t at, uint32_t *crc, size_t len)
{
	uint8_t piece[CFG_PIECE];
	size_t done = 0U;

	while (done < len) {
		size_t n = ((len - done) < CFG_PIECE) ? (len - done) : CFG_PIECE;

		if (flash_read(f, at + (uint32_t)done, piece, n) != 0) {
			return -EIO;
		}
		*crc = crc32_add(*crc, piece, n);
		done += n;
	}
	return 0;
}

/* True: the header is possible at this place (rule 2 without the CRC). */
static bool get_head(const uint8_t head[HEAD_SIZE], uint32_t at, struct image *im)
{
	im->sequence = get_u32(&head[4]);
	im->len = (uint16_t)(head[8] | ((uint32_t)head[9] << 8));
	im->format = head[10];
	im->flags = head[11];
	im->sector = (uint8_t)(at / CFG_SECTOR_SIZE);
	im->offset = (uint16_t)(at % CFG_SECTOR_SIZE);
	return (get_u32(head) == MAGIC) && (im->sequence != 0U) && (im->sequence <= SEQUENCE_MAX) &&
	       (im->len <= CFG_PAYLOAD_MAX) && ((im->len % 4U) == 0U) &&
	       ((image_size(im->len) + CFG_ALIGN) <= ((size_t)CFG_SECTOR_SIZE - im->offset));
}

/* Rule 2. 1: a good image starts here. 0: none. -EIO. A wrong CRC is read again, because a read
 * can give wrong bits without an error. */
static int image_at(const struct cfg_flash *f, uint32_t at, struct image *im)
{
	uint8_t head[HEAD_SIZE];
	uint8_t stored[CRC_SIZE];

	for (uint32_t i = 0U; i < READS; i++) {
		uint32_t crc;
		size_t size;

		if (flash_read(f, at, head, sizeof(head)) != 0) {
			return -EIO;
		}
		if (!get_head(head, at, im)) {
			return 0;
		}
		/* The CRC of the bytes that were used, not of a second read of them. */
		crc = crc32_of(head, sizeof(head));
		size = image_size(im->len);
		if ((read_crc(f, at + HEAD_SIZE, &crc, size - HEAD_SIZE - CRC_SIZE) != 0) ||
		    (flash_read(f, at + (uint32_t)size - CRC_SIZE, stored, sizeof(stored)) != 0)) {
			return -EIO;
		}
		if (get_u32(stored) == crc) {
			return 1;
		}
	}
	return 0;
}

/* 1: all bytes from the address to the end of its sector are 0xFF. 0: not. -EIO. */
static int is_blank(const struct cfg_flash *f, uint32_t from)
{
	uint32_t end = from - (from % CFG_SECTOR_SIZE) + CFG_SECTOR_SIZE;
	uint8_t piece[CFG_ALIGN];

	for (uint32_t at = from; at < end; at += CFG_ALIGN) {
		if (flash_read(f, at, piece, sizeof(piece)) != 0) {
			return -EIO;
		}
		for (size_t i = 0U; i < sizeof(piece); i++) {
			if (piece[i] != 0xFFU) {
				return 0;
			}
		}
	}
	return 1;
}

/* 1: these CFG_ALIGN bytes are the word and then 0xFF. 0: not. -EIO. */
static int is_word(const struct cfg_flash *f, uint32_t at, const uint8_t word[WORD_SIZE])
{
	uint8_t piece[CFG_ALIGN];

	if (flash_read(f, at, piece, sizeof(piece)) != 0) {
		return -EIO;
	}
	for (size_t i = WORD_SIZE; i < sizeof(piece); i++) {
		if (piece[i] != 0xFFU) {
			return 0;
		}
	}
	return (get_u32(piece) == get_u32(word)) ? 1 : 0;
}

static void note(struct scan *c, const struct image *im, bool checked)
{
	struct image in = *im;
	bool wipe = (in.flags & FLAG_WIPE) != 0U;

	c->highest = (in.sequence > c->highest) ? in.sequence : c->highest;
	if (checked && (wipe || (in.format == FORMAT)) && (in.sequence > c->solid.sequence)) {
		c->solid = in;
	}
	if (wipe) {
		if (in.sequence > c->wipe.sequence) {
			c->wipe = in;
		}
		return;
	}
	if (in.format != FORMAT) {
		if (in.sequence > c->newest_foreign[in.sector]) {
			c->newest_foreign[in.sector] = in.sequence;
		}
		return;
	}
	if (in.sequence > c->newest_ours[in.sector]) {
		c->newest_ours[in.sector] = in.sequence;
	}
	for (uint32_t i = 0U; i < CANDIDATES; i++) {
		if (in.sequence == c->candidate[i].sequence) {
			return; /* a second scan of the sector */
		}
		if (in.sequence > c->candidate[i].sequence) {
			struct image lower = c->candidate[i];

			c->candidate[i] = in;
			in = lower;
		}
	}
}

/* The slots of a sector. *end: behind the last slot without a gap before it. */
static int scan_slots(const struct cfg_flash *f, uint32_t sector, struct scan *c, uint32_t *end)
{
	uint32_t offset = CFG_MARK;

	*end = CFG_MARK;
	while (offset < CFG_SECTOR_SIZE) {
		struct image im;
		int before;
		int behind;
		int rc = image_at(f, address(sector, offset), &im);

		if (rc < 0) {
			return rc;
		}
		if (rc == 0) {
			offset += CFG_ALIGN;
			continue;
		}
		before = is_word(f, address(sector, offset - CFG_ALIGN), begin);
		offset += (uint32_t)image_size(im.len);
		behind = is_word(f, address(sector, offset), done);
		if ((before < 0) || (behind < 0)) {
			return -EIO;
		}
		note(c, &im, behind == 1);
		if ((before == 1) && (behind == 1) && (im.offset == (*end + CFG_ALIGN))) {
			*end = offset + CFG_ALIGN;
		}
	}
	return 0;
}

/* Rules 1 and 3. A damaged sector is read again, because a read can give wrong bits without an
 * error. */
static int scan_sector(const struct cfg_flash *f, uint32_t sector, struct scan *c, uint8_t *blank)
{
	c->end[sector] = CFG_SECTOR_SIZE;
	for (uint32_t i = 0U; i < READS; i++) {
		uint32_t end = 0U;
		int marked = is_word(f, address(sector, 0U), ready);
		int err = scan_slots(f, sector, c, &end);
		int rest = (end < CFG_SECTOR_SIZE) ? is_blank(f, address(sector, end)) : 1;

		if ((marked < 0) || (err != 0) || (rest < 0)) {
			return -EIO;
		}
		if ((marked == 1) && (rest == 1)) {
			c->end[sector] = (uint16_t)end;
			*blank |= (end == CFG_MARK) ? bit(sector) : 0U;
			return 0;
		}
	}
	c->damaged |= bit(sector);
	return 0;
}

/* Rule 5: the number of an image that a power cut stopped counts too. Its header can be complete,
 * and its last bits can read correctly later. */
static int highest_number(const struct cfg_flash *f, const struct scan *c, uint32_t *number)
{
	uint8_t head[HEAD_SIZE];
	struct image im;

	*number = c->highest;
	for (uint32_t at = 0U; at < (CFG_SECTORS * CFG_SECTOR_SIZE); at += CFG_ALIGN) {
		if ((c->damaged & bit(at / CFG_SECTOR_SIZE)) == 0U) {
			continue;
		}
		if (flash_read(f, at, head, sizeof(head)) != 0) {
			return -EIO;
		}
		if (get_head(head, at, &im) && (im.sequence > *number) &&
		    ((im.sequence - c->highest) <= NUMBER_WINDOW)) {
			*number = im.sequence;
		}
	}
	return 0;
}

static bool write_word(const struct cfg_flash *f, uint32_t at, const uint8_t word[WORD_SIZE])
{
	return (f->write(f->user, at, word, WORD_SIZE) == 0) && (is_word(f, at, word) == 1);
}

/* Erases, reads back and writes the mark (rule 3). Before the erase, the old mark is made invalid:
 * an erase that a power cut stops can leave the mark, and all else can read as blank by chance.
 * False: the sector is not usable. */
static bool erase(struct cfg_store *s, uint32_t sector)
{
	static const uint8_t zeros[CFG_MARK - WORD_SIZE];
	const struct cfg_flash *f = s->flash;
	uint32_t at = address(sector, 0U);

	if (is_word(f, at, ready) == 1) {
		(void)f->write(f->user, at + WORD_SIZE, zeros, sizeof(zeros));
	}
	if ((f->erase(f->user, at, CFG_SECTOR_SIZE) != 0) || (is_blank(f, at) != 1) ||
	    !write_word(f, at, ready)) {
		s->stuck |= bit(sector);
		return false;
	}
	s->blank |= bit(sector);
	return true;
}

/* Reads the payload, with the CRC over the bytes that were read. 1, 0 (wrong), -EIO. */
static int load(const struct cfg_flash *f, const struct image *im, uint8_t *payload)
{
	uint32_t at = address(im->sector, im->offset);
	size_t size = image_size(im->len);
	size_t used = HEAD_SIZE + (size_t)im->len;
	uint8_t stored[CRC_SIZE];
	uint8_t head[HEAD_SIZE];
	uint32_t crc;

	put_head(head, im);
	crc = crc32_of(head, sizeof(head));
	if ((im->len > 0U) && (flash_read(f, at + HEAD_SIZE, payload, im->len) != 0)) {
		return -EIO;
	}
	crc = crc32_add(crc, payload, im->len);
	if ((read_crc(f, at + (uint32_t)used, &crc, size - CRC_SIZE - used) != 0) ||
	    (flash_read(f, at + (uint32_t)size - CRC_SIZE, stored, sizeof(stored)) != 0)) {
		return -EIO;
	}
	return (get_u32(stored) == crc) ? 1 : 0;
}

/* The sector with the highest number above that of the last wipe, or none. */
static uint8_t newest(const struct scan *c, const uint32_t of[CFG_SECTORS], uint8_t without)
{
	uint32_t high = c->wipe.sequence;
	uint8_t keep = 0U;

	for (uint32_t i = 0U; i < CFG_SECTORS; i++) {
		if ((of[i] > high) && ((without & bit(i)) == 0U)) {
			high = of[i];
			keep = bit(i);
		}
	}
	return keep;
}

/* Erases each sector that is not blank and not in `keep`, at most one time in a start. A sector
 * with a failed copy has no old settings: the next start erases it. True: no error. */
static bool erase_all(struct cfg_store *s, uint8_t keep)
{
	uint8_t skip = s->blank | s->refused | s->stuck | keep;

	for (uint32_t i = 0U; i < CFG_SECTORS; i++) {
		if ((skip & bit(i)) == 0U) {
			(void)erase(s, i); /* a failure is in s->stuck */
		}
	}
	return (s->stuck & (uint8_t)~keep) == 0U;
}

/* Rule 9. */
static int place(size_t size, struct cfg_store *s, uint32_t spare, uint32_t *offset)
{
	if (s->sequence >= SEQUENCE_MAX) {
		return -ENOSPC;
	}
	if (size > ((size_t)CFG_SECTOR_SIZE - s->end)) {
		uint32_t next = ((uint32_t)s->sector + 1U) % CFG_SECTORS;

		if (count(s->blank) <= spare) {
			return -ENOSPC;
		}
		while ((s->blank & bit(next)) == 0U) {
			next = (next + 1U) % CFG_SECTORS;
		}
		s->blank &= (uint8_t)~bit(next);
		s->sector = (uint8_t)next;
		s->end = CFG_MARK;
	}
	*offset = address(s->sector, s->end);
	s->end = (uint16_t)(s->end + size);
	s->sequence++;
	return 0;
}

/* The CFG_ALIGN bytes of an image from offset `from`; the last four bytes of the image are `crc`.
 */
static void make_piece(uint8_t piece[CFG_ALIGN], size_t from, const struct image *im, uint32_t crc,
		       const uint8_t *payload)
{
	uint8_t head[HEAD_SIZE];

	put_head(head, im);
	for (size_t i = 0U; i < CFG_ALIGN; i++) {
		size_t at = from + i;

		if (at < HEAD_SIZE) {
			piece[i] = head[at];
		} else if (at < (HEAD_SIZE + (size_t)im->len)) {
			piece[i] = payload[at - HEAD_SIZE];
		} else {
			piece[i] = 0U;
		}
	}
	if ((from + CFG_ALIGN) == image_size(im->len)) {
		put_u32(&piece[CFG_ALIGN - CRC_SIZE], crc);
	}
}

static bool same(const uint8_t *a, const uint8_t *b, size_t len)
{
	for (size_t i = 0U; i < len; i++) {
		if (a[i] != b[i]) {
			return false;
		}
	}
	return true;
}

/* Rule 11 for the start itself: a slot at `at`, and the word behind it only after the check. */
static bool write_slot(const struct cfg_flash *f, uint32_t at, const struct image *im,
		       const uint8_t *payload)
{
	size_t size = image_size(im->len);
	uint32_t body = at + CFG_ALIGN;
	uint8_t piece[CFG_ALIGN];
	uint8_t back[CFG_ALIGN];
	uint32_t crc = 0U;

	if (!write_word(f, at, begin)) {
		return false;
	}
	for (size_t i = 0U; i < size; i += CFG_ALIGN) {
		bool last = (i + CFG_ALIGN) == size;

		make_piece(piece, i, im, 0U, payload);
		crc = crc32_add(crc, piece, last ? (CFG_ALIGN - CRC_SIZE) : CFG_ALIGN);
		make_piece(piece, i, im, crc, payload);
		if (f->write(f->user, body + (uint32_t)i, piece, sizeof(piece)) != 0) {
			return false;
		}
	}
	for (size_t i = 0U; i < size; i += CFG_ALIGN) {
		make_piece(piece, i, im, crc, payload);
		if ((flash_read(f, body + (uint32_t)i, back, sizeof(back)) != 0) ||
		    !same(piece, back, sizeof(back))) {
			return false;
		}
	}
	return write_word(f, body + (uint32_t)size, done);
}

/* Rule 12: a new, checked copy of `from` in a blank sector. If none is blank, erases one that has
 * neither `from` nor the last image that was checked before a cut. */
static bool copy(struct cfg_store *s, const struct scan *c, const struct image *from,
		 const uint8_t *payload)
{
	uint8_t keep = bit(from->sector) | ((c->solid.sequence != 0U) ? bit(c->solid.sector) : 0U);
	uint8_t foreign = newest(c, c->newest_foreign, 0U);
	struct image im = {.len = from->len, .format = FORMAT, .flags = from->flags & FLAG_WIPE};
	uint32_t at = 0U;

	s->sector = from->sector;
	for (;;) {
		s->end = CFG_SECTOR_SIZE;
		/* the settings of a newer format as the last ones */
		for (uint32_t i = 0U; (i < (2U * CFG_SECTORS)) && (s->blank == 0U); i++) {
			uint8_t not_now = keep | s->refused | s->stuck;

			not_now |= (i < CFG_SECTORS) ? foreign : 0U;
			if ((not_now & bit(i % CFG_SECTORS)) == 0U) {
				(void)erase(s, i % CFG_SECTORS);
			}
		}
		if (place(slot_size(im.len), s, 0U, &at) != 0) {
			return false;
		}
		im.sequence = s->sequence;
		if (write_slot(s->flash, at, &im, payload)) {
			return true;
		}
		s->refused |= bit(s->sector);
	}
}

/* Rule 13. */
static int start_with_settings(struct cfg_store *s, const struct scan *c, uint32_t candidate,
			       const uint8_t *payload)
{
	const struct image *im = &c->candidate[candidate];
	uint8_t keep;

	s->sector = im->sector;
	s->end = c->end[im->sector];
	s->keep = bit(im->sector) | ((c->solid.sequence != 0U) ? bit(c->solid.sector) : 0U);
	if ((candidate != 0U) || ((c->damaged & bit(im->sector)) != 0U)) {
		if (!copy(s, c, im, payload)) {
			return 0; /* nothing more is erased, and there is no room */
		}
	}
	s->keep = bit(s->sector);
	keep = s->keep;
	keep |= newest(c, c->newest_ours, keep | c->damaged);
	keep |= newest(c, c->newest_foreign, 0U);
	(void)erase_all(s, keep); /* a failure is in s->stuck */
	return 0;
}

/* Rules 16 and 17. */
static int start_after_wipe(struct cfg_store *s, const struct scan *c)
{
	const struct image *im = &c->wipe;

	s->sector = im->sector;
	s->end = c->end[im->sector];
	if ((im->offset != (CFG_MARK + CFG_ALIGN)) || ((c->damaged & bit(im->sector)) != 0U)) {
		if (!copy(s, c, im, NULL)) {
			return -ENOTEMPTY;
		}
	}
	return erase_all(s, bit(s->sector)) ? -ENOENT : -ENOTEMPTY;
}

int cfg_store_start(struct cfg_store *s, const struct cfg_flash *flash, uint8_t *payload,
		    size_t *len)
{
	struct scan c = {0};
	uint8_t foreign;
	uint32_t i = 0U;
	int rc = 0;

	*len = 0U;
	*s = (struct cfg_store){
	    .flash = flash, .sector = CFG_SECTORS - 1U, .end = CFG_SECTOR_SIZE, .closed = true};
	for (uint32_t n = 0U; n < CFG_SECTORS; n++) {
		if (scan_sector(flash, n, &c, &s->blank) != 0) {
			return -EIO; /* rule 4 */
		}
	}
	if (highest_number(flash, &c, &s->sequence) != 0) {
		return -EIO;
	}
	s->sequence += (c.damaged != 0U) ? DAMAGED_SKIP : 0U;
	while ((i < CANDIDATES) && (c.candidate[i].sequence > c.wipe.sequence) && (rc == 0)) {
		for (uint32_t n = 0U; (n < READS) && (rc == 0); n++) {
			rc = load(flash, &c.candidate[i], payload);
		}
		i += (rc == 0) ? 1U : 0U;
	}
	if ((rc < 0) || ((rc == 0) && (i > 0U))) {
		return -EIO; /* there are settings, but none reads correctly: change nothing */
	}
	foreign = newest(&c, c.newest_foreign, 0U);
	if (rc == 1) {
		*len = c.candidate[i].len;
		rc = start_with_settings(s, &c, i, payload);
	} else if ((c.wipe.sequence != 0U) && (foreign == 0U)) {
		rc = start_after_wipe(s, &c);
	} else {
		/* The image with the flag goes last, so a cut cannot bring old settings back. */
		uint8_t last = (c.wipe.sequence != 0U) ? bit(c.wipe.sector) : 0U;

		bool ok = erase_all(s, foreign | last);

		ok = ok && erase_all(s, foreign);
		rc = (ok || (last == 0U)) ? -ENOENT : -ENOTEMPTY; /* rule 17 */
	}
	s->closed = (rc != 0) && (rc != -ENOENT);
	return rc;
}

/* spare: the number of blank sectors that must stay (rule 9). */
static int make_slot(struct cfg_store *s, uint8_t slot[CFG_SLOT_MAX], struct image im,
		     uint32_t spare, uint32_t *offset)
{
	size_t len = im.len;
	size_t end = CFG_ALIGN + image_size(len);
	int err = place(slot_size(len), s, spare, offset);

	if (err != 0) {
		return err;
	}
	im.sequence = s->sequence;
	for (size_t i = 0U; i < CFG_ALIGN; i++) {
		slot[i] = 0xFFU;
		slot[end + i] = 0xFFU;
	}
	put_u32(slot, get_u32(begin));
	put_u32(&slot[end], get_u32(done));
	put_head(&slot[CFG_ALIGN], &im);
	for (size_t i = CFG_HEAD + len; i < end; i++) {
		slot[i] = 0U;
	}
	put_u32(&slot[end - CRC_SIZE], crc32_of(&slot[CFG_ALIGN], end - CFG_ALIGN - CRC_SIZE));
	return 0;
}

int cfg_store_begin(struct cfg_store *s, uint8_t slot[CFG_SLOT_MAX], size_t len, bool wipe,
		    uint32_t *offset, size_t *size)
{
	struct image im = {
	    .len = (uint16_t)len, .format = FORMAT, .flags = wipe ? (uint8_t)FLAG_WIPE : 0U};

	if (s->closed) {
		return -EROFS;
	}
	if ((len > CFG_PAYLOAD_MAX) || ((len % 4U) != 0U) || (wipe && (len != 0U))) {
		return -EINVAL;
	}
	*size = slot_size(len);
	return make_slot(s, slot, im, wipe ? 0U : 1U, offset);
}

void cfg_store_failed(struct cfg_store *s) { s->end = CFG_SECTOR_SIZE; }

static bool put_part(const struct cfg_flash *f, uint32_t at, const uint8_t *from, size_t len)
{
	uint8_t back[CFG_ALIGN];

	if (f->write(f->user, at, from, len) != 0) {
		return false;
	}
	for (size_t i = 0U; i < len; i += CFG_ALIGN) {
		if ((flash_read(f, at + (uint32_t)i, back, sizeof(back)) != 0) ||
		    !same(&from[i], back, sizeof(back))) {
			return false;
		}
	}
	return true;
}

/* In the order of cfg_store.h. */
static bool put_slot(const struct cfg_flash *f, uint32_t at, const uint8_t *slot, size_t size)
{
	size_t last = size - CFG_ALIGN;

	return put_part(f, at, slot, CFG_ALIGN) &&
	       put_part(f, at + CFG_ALIGN, &slot[CFG_ALIGN], last - CFG_ALIGN) &&
	       put_part(f, at + (uint32_t)last, &slot[last], CFG_ALIGN);
}

int cfg_store_put(struct cfg_store *s, uint8_t slot[CFG_SLOT_MAX], size_t len)
{
	uint32_t at = 0U;
	size_t size = 0U;

	for (uint32_t i = 0U; i < 2U; i++) {
		int err = cfg_store_begin(s, slot, len, false, &at, &size);

		if (err != 0) {
			return err;
		}
		if (put_slot(s->flash, at, slot, size)) {
			s->keep = bit(s->sector);
			return 0;
		}
		cfg_store_failed(s);
	}
	return -EIO;
}

/* Each sector that is not blank and not in `keep`, also one where a copy failed. */
static int erase_others(struct cfg_store *s, uint8_t keep)
{
	s->refused = 0U;
	return erase_all(s, keep) ? 0 : -ENOTEMPTY;
}

int cfg_store_purge(struct cfg_store *s, uint8_t slot[CFG_SLOT_MAX], size_t len)
{
	const struct image im = {.len = (uint16_t)len, .format = FORMAT};
	uint32_t at = 0U;

	if (s->closed) {
		return -EROFS;
	}
	if ((len > CFG_PAYLOAD_MAX) || ((len % 4U) != 0U)) {
		return -EINVAL;
	}
	for (;;) {
		s->end = CFG_SECTOR_SIZE; /* a sector of its own */
		for (uint32_t i = 0U; (i < CFG_SECTORS) && (s->blank == 0U); i++) {
			if (((s->keep | s->refused | s->stuck) & bit(i)) == 0U) {
				(void)erase(s, i);
			}
		}
		if (make_slot(s, slot, im, 0U, &at) != 0) {
			return -ENOSPC;
		}
		if (put_slot(s->flash, at, slot, slot_size(len))) {
			s->keep = bit(s->sector);
			return erase_others(s, s->keep);
		}
		s->refused |= bit(s->sector);
	}
}

int cfg_store_format(struct cfg_store *s)
{
	if (s->closed && (s->sequence == 0U)) {
		s->sequence = SEQUENCE_UNKNOWN; /* the start could not read the numbers */
	}
	s->closed = false;
	s->keep = 0U;
	cfg_store_failed(s);
	if (erase_others(s, 0U) != 0) {
		return -ENOTEMPTY;
	}
	s->sequence = 0U; /* no other number exists */
	return 0;
}

bool cfg_store_room(const struct cfg_store *s)
{
	return !s->closed && (s->sequence < SEQUENCE_MAX) &&
	       (((size_t)CFG_SECTOR_SIZE - s->end >= CFG_SLOT_MAX) || (count(s->blank) > 1U));
}
