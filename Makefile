PY      ?= python3
W       ?= 2560
H       ?= 1440
PALETTE ?= cream

.PHONY: gen preview gif all

## generate everything, e.g. `make gen W=1920 H=1080 PALETTE=night`
gen:
	$(PY) src/gen.py $(W) $(H) --palette $(PALETTE)

## PREVIEW.png and PREVIEW-plymouth.png from the current assets
preview:
	$(PY) src/preview.py

## same plus the animated PREVIEW-plymouth.gif
gif:
	$(PY) src/preview.py --gif

all: gen preview
