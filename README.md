# purrr-boot

A minimal cat theme for [rEFInd](https://www.rodsbooks.com/refind/) and
[Plymouth](https://www.freedesktop.org/wiki/Software/Plymouth/). Little line
drawn kitties instead of OS logos, a cushion for the one you picked and a cat
taking a nap in the corner while you decide.

![rEFInd preview](PREVIEW.png)

While you boot the cat breathes, some z's float up and a ball of yarn rolls
along with the progress. When it's done the cat wakes up.

![Plymouth preview](PREVIEW-plymouth.gif)

## Why purrr?

My girlfriend Ashley is building [purrr.chat](https://purrr.chat), a cat themed
chat app, and there's a whole little purrr world around it by now (her code
lives on [git.purrr.chat](https://git.purrr.chat)). This theme is my small
addition to it, so it's named after purrr and the cats are kind of its
mascots. Come say hi and
[join the purrr community den](https://purrr.chat/i/community?from=purrr-boot) :3

## The kitty icons

![the sleeping cat and the kitty icons up close](docs/kitties.png)

Every OS gets a cat with a little collar tag that has the logo on it. Arch is
the one sitting, Windows is the one stretching (it needs a while to get
going), plain Linux is a cat loaf and everything else gets a cat face. The one with
the shield is for a secure gaming boot entry (`vg-secure.efi`). The
tools at the bottom sit inside a cat head.

Want a different cat for your OS? Look at `POSES` in `src/gen.py`.

## Install

Any distro, straight from the repo:

```
git clone https://github.com/FaeArtz/purrr-boot
cd purrr-boot
sudo ./install.sh refind
sudo ./install.sh plymouth     # optional, the boot animation
```

Debian, Ubuntu, Mint, Pop!_OS: grab the `.deb` from the
[latest release](https://github.com/FaeArtz/purrr-boot/releases/latest), then

```
sudo apt install ./purrr-boot_*_all.deb
sudo /usr/share/purrr-boot/install.sh refind
sudo /usr/share/purrr-boot/install.sh plymouth     # optional
```

Fedora, openSUSE: grab the `.rpm` from the same page, then

```
sudo dnf install ./purrr-boot-*.noarch.rpm    # openSUSE: sudo zypper install ./...
sudo /usr/share/purrr-boot/install.sh refind
sudo /usr/share/purrr-boot/install.sh plymouth     # optional
```

The packages only put everything into `/usr/share/purrr-boot`, nothing changes
on your system until you run `install.sh`. After an update, run it again.

Pick a palette with `--palette night`, `--palette oled` or `--palette purrr`
(see below), the default is `cream`.

If you have python with pillow installed, the script draws the theme fresh for
your screen size and puts your hostname on it. Without it you get the ready
made version, which is 2560x1440 with "purrr" in the corner and gets scaled to
your screen. If the size it finds is wrong (laptop plus external screen for
example), pass it yourself: `--size 1920x1080`.

`refind` copies the theme into `themes/purrr-boot/` of your rEFInd directory
(auto-detected, or pass the path at the end) and adds the include line to
`refind.conf`. If another theme is included there, that line gets commented
out, so going back is just swapping the `#`.

`plymouth` copies the theme to `/usr/share/plymouth/themes/purrr-boot` and
makes it the default. Plymouth runs from the initramfs, so rebuild it after
every install or update of the theme. If you never used Plymouth before, it
also has to be in your initramfs and `quiet splash` has to be on your kernel
command line. The script tells you how for your distro (mkinitcpio,
update-initramfs or dracut).

## Colors

Four palettes come with it:

**cream** (default), like a sketchbook
![cream](docs/palette-cream.png)

**night**, dark with chalky cream lines, the cats turn into little black cats
![night](docs/palette-night.png)

**oled**, pure black for people who don't like the creamy look (and on OLED
screens the black pixels are actually off)
![oled](docs/palette-oled.png)

**purrr**, in the colors of the purrr.chat logo
![purrr](docs/palette-purrr.png)

### Making your own

Copy one of the files in `palettes/`, change the colors and install with
`--palette yourname`. Every color is `#rrggbb`:

| key | where it shows up |
| --- | --- |
| `bg` | the background, and the inside of every cat |
| `ink` | all the lines, the text, the logos |
| `soft` | quiet stuff: the z's, the blanket, the key hint words, the seam on the cushion |
| `cushion` | the cushion under the selected entry |
| `accent` | the ball of yarn and the little paws |
| `blush` | the cheeks |

`bg` and `ink` need a lot of contrast, the rest is up to you. To look at it
without rebooting:

```
python src/gen.py --palette yourname
python src/preview.py --dir build/yourname --to /tmp
```

Made a nice one? PRs welcome.

## Credits

All the cats are drawn in code (`src/cats.py`), there are no image files made
by hand in here.

The font is [Nunito](https://github.com/googlefonts/nunito) (SIL Open Font
License, see `src/fonts/OFL-Nunito.txt`). The OS logos and menu icons come from
[Nerd Fonts](https://www.nerdfonts.com/) and belong to their projects. The 59
glyphs the theme uses are bundled as a small subset font
(`src/fonts/purrr-glyphs.ttf`, OFL, see `src/fonts/OFL-purrr-glyphs.txt`), so
drawing works without installing a Nerd Font.

My other theme: [finn-term](https://github.com/FaeArtz/refind-finn-term),
terminal style in black, purple and pink.

## License

MIT, see [LICENSE](LICENSE). Nunito and the glyph subset are OFL.
