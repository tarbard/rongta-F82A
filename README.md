# Rongta F82A Linux driver

An unofficial CUPS driver for the Rongta F82A portable A4 thermal printer
(USB ID `0fe6:811e`, 203 dpi). It is a small Python filter and a PPD file, and
contains no vendor code. It is not affiliated with or endorsed by Rongta.

## Status

Tested on Fedora 43 with CUPS 2.4, over USB, with one F82A: full A4 pages, and
printing over the network from a second Fedora computer. A5, US Letter, the
darkness settings and other distributions are untested, as are other Rongta
models. Bluetooth is not supported.

The USB ID is shared with other printers that use different print formats, so
check that yours identifies itself as `F82A`:

    lpinfo -v | grep F82A

## Requirements

- CUPS and cups-filters
- Python 3 (standard library only)
- `pdftoppm`, from `poppler-utils`

## Install

Switch the printer on, plug it in, then run:

    ./install.sh
    lp -d F82A a4-test.pdf

The script uses `sudo` to copy the filter to `/usr/lib/cups/filter/f82a` and
create a print queue called `F82A`.

To uninstall:

    sudo lpadmin -x F82A
    sudo rm /usr/lib/cups/filter/f82a

## Options

| Option | Values | Default |
|---|---|---|
| `PageSize` | `A4`, `A5`, `Letter` | `A4` |
| `Darkness` | `4`, `8`, `12`, `15` | `8` |
| `TrimBlank` | `True` skips blank space at the end of each page, for roll paper | `False` |

For example: `lp -d F82A -o Darkness=12 -o TrimBlank=True file.pdf`

The printed width is 1600 dots (200 mm), centred on the page.

## Share on the local network

`share.sh` needs firewalld and systemd. **Anyone on the local network can then
print without a password.**

    ./share.sh        # start sharing
    ./share.sh off    # stop sharing

Other computers should find the printer automatically. To add it by hand on
Linux, replace `ADDRESS` with the IP address of the computer it is plugged into:

    sudo lpadmin -p F82A -E -v ipp://ADDRESS:631/printers/F82A -m everywhere

## Files

| File | Purpose |
|---|---|
| `f82a.py` | Packet encoder and CUPS filter |
| `F82A.ppd` | Paper sizes and print options |
| `install.sh` | Installs the filter and creates the queue |
| `share.sh` | Turns network sharing on or off |
| `a4-test.pdf` | Full A4 test page |
| `testpage.py` | Writes a short test strip as raw printer data (needs Pillow) |

## Protocol

The F82A did not respond to plain ESC/POS, TSPL or CPCL in testing. It uses
Rongta's format of packets. All numbers are little endian.

    A3 1E 1C 00 | body length (u16) | body | CRC-32 of body (u32)

    body: flags (u8) | 05 | command (u8) | data length (u16) | data

The CRC is the standard CRC-32 with a start value of `0x76953521`, as in
`zlib.crc32(body, 0x76953521)`. Flags are `11`, or `10` for image data.

| Command | Meaning | Data |
|---|---|---|
| `07` | Speed | u8 |
| `04` | Darkness | `03`, coarse (u8, up to 15), fine (u8, up to 15) |
| `0B` | Start image | none |
| `0D` | Image data | see below |
| `0C` | End image | none |
| `08` | Feed | `01`, distance (u16) |

Image data: packet index (u16), remaining length (u16), format (u8, `01` for
uncompressed), bytes per row (u16), first row number (u16), `0000`, then the
rows. Each dot is one bit, 1 = black, leftmost dot in the highest bit. The
vendor driver keeps packets within 4096 bytes and normally sends
Huffman-compressed data (format `11`), which this driver does not implement.

## License

MIT, see [LICENSE](LICENSE).
