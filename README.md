# purrr-boot

A minimal cat theme for [rEFInd](https://www.rodsbooks.com/refind/) and
[Plymouth](https://www.freedesktop.org/wiki/Software/Plymouth/). Line drawn
kitties instead of OS logos, a cushion for the one you picked and a cat
sleeping in the corner while you decide.

![rEFInd preview](PREVIEW.png)

While booting the cat breathes, little z's float up and a ball of yarn rolls
along with the progress. When the boot is done the cat wakes up.

![Plymouth preview](PREVIEW-plymouth.gif)

Named after [purrr.chat](https://purrr.chat), a chat app my partner Ashley is
building. Go check it out :3

## The kitty icons

Every OS gets a cat with a little collar tag that has the logo on it. Arch is
the sitting one, Windows is the one stretching (it needs a while to get going),
plain Linux is the cat loaf and everything else gets a cat face. The tools at
the bottom sit inside a cat head.

Want a different cat for your OS? Look at `POSES` in `src/gen.py`.

## Install

```
git clone https://github.com/FaeArtz/purrr-boot
cd purrr-boot
sudo ./install.sh refind
sudo ./install.sh plymouth
```

`refind` copies the theme into `themes/purrr-boot/` of your rEFInd directory
(auto-detected, or pass the path) and adds the include line to `refind.conf`.
If another theme is included there, that line gets commented out.

`plymouth` copies the theme to `/usr/share/plymouth/themes/purrr-boot` and
makes it the default. If you never used Plymouth before you also need the
`plymouth` hook in `/etc/mkinitcpio.conf`, `quiet splash` on your kernel
command line and a `mkinitcpio -P` afterwards. The script reminds you.

The images in the repo are made for 2560x1440 with my hostname on them, so
for anything else regenerate first.

## Make it yours

You need `python-pillow` and the JetBrains Mono Nerd Font (for the OS logos on
the tags). Nunito is in the repo.

```
python src/gen.py 1920 1080              # your resolution
python src/gen.py --hostname mybox       # your name in the corner
python src/gen.py --palette night        # dark, or oled for pure black
python src/preview.py --gif              # optional: rebuild the previews
```

or `make gen W=1920 H=1080 PALETTE=night`, then run the install script again.

## Colors

Three palettes come with it:

**cream** (default)
![cream](docs/palette-cream.png)

**night**
![night](docs/palette-night.png)

**oled**, pure black for people who don't like the creamy look (and for OLED
screens, the black pixels are actually off)
![oled](docs/palette-oled.png)

For your own, copy one of the files in `palettes/`, change the colors and run
`python src/gen.py --palette yourfile`. Every color is `#rrggbb`:

| key | where it shows up |
| --- | --- |
| `bg` | the background, and the inside of every cat |
| `ink` | all the lines, the text, the logos |
| `soft` | quiet stuff: the z's, the blanket, the key hint words, the seam on the cushion |
| `cushion` | the cushion under the selected entry |
| `accent` | the ball of yarn and the little paws |
| `blush` | the cheeks |

`bg` and `ink` should have a lot of contrast, the rest is up to you. Made a nice
one? PRs welcome.

## Credits

All cats are drawn in code (`src/cats.py`), no image files involved.

The font is [Nunito](https://github.com/googlefonts/nunito) (SIL Open Font
License, see `src/fonts/OFL-Nunito.txt`). The OS logos come from
[Nerd Fonts](https://www.nerdfonts.com/) and belong to their projects.

My other themes:
[finn-term](https://github.com/FaeArtz/refind-finn-term)

## License

MIT, see [LICENSE](LICENSE). Nunito is OFL.
