# Antigravity: full animation pack (round 4)

Goal: redraw every pose from scratch as **smooth loops** and at **the same scale**.

Ask for **3 images** instead of one giant sheet. With 9 rows in one image the quality drops and
the frames get smaller. Ask for all of them **in the same Antigravity chat**, one after another.

Attach: `<folder>\lara.jpg`, `lara2.jpg`, `lara_walk_8frames.jpg` (your cat's reference images).

Save as: `<folder>\pack\A.png`, `B.png`, `C.png`

The **first row of every image is a single SCALE frame**: always the same standing cat.
The importer works out each image's scale from that frame, so you no longer have to
guess the `--pixel` value by hand.

---

## 1) Shared rules: paste at the START of every prompt

```
Don't write code. Use your image generation tool.

Draw a pixel art sprite sheet of EXACTLY the same cat as in "lara.jpg" /
"lara2.jpg" / "lara_walk_8frames.jpg": same pixel art style, same pixel size,
same palette, brown-grey tabby stripes, black tail tip, white chin, green eyes,
crisp 1px dark outline, no anti-aliasing, no blur, no gradients.

LAYOUT RULES (very important):
- Flat solid dark purple background (#2a2640), nothing else on it.
- One animation per row, frames left to right, wide empty gaps (at least
  20 pixels) between frames and between rows. Frames must never touch.
- Cat faces RIGHT in every frame.
- The cat is the SAME SIZE in every frame of every row: the body length and
  head size never change. Only the pose changes.
- Animations are SMOOTH: each frame changes only a little from the previous
  one, like real in-between frames. The last frame flows back into the first.
- Row 0 is a single SCALE frame: the cat standing still, side view, all four
  paws on the ground, tail up, exactly like the first walk frame of
  "lara_walk_8frames.jpg". Draw it identically in every sheet I ask for.
```

---

## 2) Image A: walk and run (`A.png`)

```
Rows (top to bottom):

Row 0 - SCALE: 1 frame (see rules).

Row 1 - WALK, 8 frames, looping. Body, head and tail keep the same shape;
only a 1-pixel body bob. Legs: FL/BL = near front/back leg (slightly lighter),
FR/BR = far front/back leg (slightly darker). Diagonal pairs move together.
 1: FL fwd down, BR fwd down, FR back down, BL back down
 2: FL under body, BL under body, FR+BR lifted and swinging forward
 3: FR+BL reaching forward (lifted), FL+BR pushing back
 4: FR+BL fwd touching down, FL+BR back, lifting off
 5: mirror of 1: FR fwd down, BL fwd down, FL back down, BR back down
 6: FR+BR under body, FL+BL lifted and swinging forward
 7: FL+BR reaching forward (lifted), FR+BL pushing back
 8: FL+BR fwd touching down, FR+BL back, lifting off  -> flows into 1

Row 2 - RUN (gallop), 6 frames, looping. Same cat size as WALK.
 1: gather - all four paws close together under the belly, back arched up
 2: push - hind legs push back, front legs reach forward, body stretching
 3: full stretch - body long and flat, front legs fully forward, hind legs
    fully back, all paws OFF the ground
 4: front paws land, hind legs still in the air behind
 5: front legs push back under the body, hind legs swing forward
 6: hind paws land just behind the front paws, back starts to arch
    -> flows into 1
 The tail streams straight back behind the body in all frames.
```

## 3) Image B: jump, climb, being held (`B.png`)

```
Rows (top to bottom):

Row 0 - SCALE: 1 frame (see rules).

Row 1 - JUMP, 6 frames, one jump (not looping):
 1: crouch - hind legs bent, body low, looking up-right
 2: push off - hind legs extending, front legs lifting
 3: rising - body diagonal pointing up-right, front legs reaching up,
    hind legs stretched back
 4: top - body horizontal and stretched, legs tucked a little
 5: falling - front legs reaching down to land, body tilting down
 6: landing - front paws on the ground, hind legs coming down, slight crouch

Row 2 - CLIMB, 6 frames, looping. The cat climbs straight up a vertical wall
that is on its RIGHT side (the wall is NOT drawn). Body vertical, head at the
top, belly toward the wall (right), claws out. The cat is the same size as
in WALK, only rotated upright.
 1: right-side front paw high, left-side front paw low, hind legs bent
 2: hind legs pushing up, body slides up 2 pixels
 3: left-side front paw reaches up high, right-side front paw low
 4: mirror of 1
 5: mirror of 2
 6: mirror of 3  -> flows into 1
 The tail hangs down and swings a little from side to side.

Row 3 - HOLD, 4 frames, looping. The cat is held by the scruff of the neck
(the hand is NOT drawn): body hangs straight down, front paws dangling,
hind legs dangling, tail hanging down. Slightly annoyed but cute.
 1: still   2: hind legs kick a little   3: still, tail swings   4: front paws wiggle
```

## 4) Image C: sit, sleep, meow, Zzz (`C.png`)

```
Rows (top to bottom):

Row 0 - SCALE: 1 frame (see rules).

Row 1 - IDLE, 6 frames, looping. The cat sits, side view, facing right.
Only the tail moves: it sweeps slowly in a smooth arc
(down -> half up -> up -> curl tip -> half down -> down). Frame 4 also blinks.

Row 2 - SLEEP, 4 frames, looping. Curled up in a round loaf, eyes closed,
tail wrapped around the body. Slow breathing: the body grows by 1 pixel
on top in frames 2-3 and shrinks back in frame 4.

Row 3 - MEOW, 4 frames. Sitting like IDLE frame 1.
 1: mouth closed  2: head lifts a little, mouth half open
 3: mouth wide open  4: mouth half open, head lowering

Row 4 - ZZZ, 4 frames of a sleep effect only (NO cat): small pale-lavender
pixel letters "Z z z" with a 1px dark outline, about 1/4 of the cat's height,
floating up a little each frame and the top letter fading out.
```

## 5) Image D: new behaviours and items (`D.png`)

```
Rows (top to bottom):

Row 0 - SCALE: 1 frame (see rules).

Row 1 - GROOM, 6 frames, looping. The cat sits (like IDLE) and licks its raised
front paw, then wipes its face with it:
 1: sitting, paw lifted to the mouth  2: tongue out licking the paw
 3: paw down a little  4: paw wipes over the ear  5: paw wipes the cheek
 6: paw back at the mouth -> flows into 1

Row 2 - STRETCH, 6 frames, one stretch (not looping), side view:
 1: standing  2: front legs reaching far forward, chest going down
 3: full "downward dog": chest low, rear up high, tail up, mouth open (yawn)
 4: rear coming down  5: hind legs stretched back one after the other
 6: standing again

Row 3 - CROUCH, 4 frames, looping. Hunting crouch before a pounce: body low to
the ground, eyes wide, looking right, rear end up a little and wiggling
left-right between frames, tail low and twitching.

Row 4 - POUNCE, 4 frames, one pounce: 1 push off from the crouch,
 2 flying forward, body long and flat, front paws reaching ahead,
 3 front paws coming down onto the prey, 4 landed, paws pressed on the ground.

Row 5 - EAT, 4 frames, looping. The cat stands with its head down into a
food bowl (the bowl is NOT drawn), chewing: head moves down/up a little.

Row 6 - ITEMS (not the cat, small, same pixel size and outline):
 frame 1: a small round pet food bowl full of brown kibble (about 1/3 of the
          cat's length wide),
 frame 2: the same bowl empty,
 frame 3: a small grey toy mouse with a pink nose and a long thin tail
          (about 1/4 of the cat's length), side view, facing right.
```

---

## What to tell Antigravity when something goes wrong

- If the cat grows or shrinks from row to row:
  "The cat in every row must be exactly as big as the SCALE frame in row 0."
- If frames touch each other: "Put much wider gaps between the frames."
- If the legs get tangled: "Frames 1 and 5 must be mirror poses; legs must clearly alternate."
- If one row came out badly, ask for that row only. For example:
  "Redraw only row 2 (CLIMB) of B.png, same cat, same scale, same layout."

Then import the images with `tools/import_sheet.py` (see `--help` for the row and scale
options).

## E: Control panel UI kit (ui.png)

```
Draw a PIXEL ART GAME MENU UI KIT for a cozy desktop-cat app, in the same pixel
art style and pixel size as the cat sheets (crisp 1px dark outline, no
anti-aliasing, no blur, no gradients, limited palette). Theme: warm, cozy
cat game: honey-brown wood frame, cream/parchment inner panels, small orange
and soft green accents, matching the brown-grey tabby cat "Lara".

LAYOUT RULES:
- Flat solid dark purple background (#2a2640), nothing else on it.
- Every piece is a separate object with wide empty gaps (at least 24 px).
- One group per row, top to bottom, exactly in this order.
- NO TEXT anywhere except the title in row 5.

Row 0 - PANEL: 2 objects.
 1: big window frame, about 200x150 pixel-art pixels: thick wood border with
    rounded corners and a cream parchment inside. The border must be UNIFORM
    along each side (decoration only in the 4 corners) so it can be stretched.
 2: small inner card, about 120x50: thin wood border, slightly darker cream inside,
    uniform sides.
Row 1 - BUTTON: 3 objects, the same empty wide rounded pixel button (about 64x20,
    no text, no icon), uniform left/right ends: normal, hover (lighter), pressed
    (darker and 1 pixel lower).
Row 2 - ICONS: 8 objects, each about 16x16 pixel-art pixels, same outline style:
    food bowl with kibble, grey toy mouse, crescent moon (sleep), sun (wake up),
    cat paw print (call the cat), alarm clock (break reminder), speaker with sound
    waves, speaker muted (with an X).
Row 3 - CONTROLS: 4 objects: a slider track (about 80x6, uniform middle),
    a round slider knob (about 10x10), an empty checkbox (12x12),
    the same checkbox ticked with a green check.
Row 4 - PORTRAIT: 1 object: Lara's head and shoulders facing the viewer (same
    cat: brown-grey tabby, green eyes, white chin), inside a round wood frame,
    about 48x48.
Row 5 - TITLE: 1 object: the word "LARA" in chunky pixel letters, cream with dark
    outline and a small paw print after it, about 80x20.
```

## F: Accessories (F_accessories.png)

The app draws these four accessories from simple built-in pixel patterns. To get nicer
versions from Antigravity, paste the prompt below, save the result as
`F_accessories.png` and run this in the project folder:

    .venv\Scripts\python tools\import_accessories.py <folder>\F_accessories.png --pixel=3

(`--pixel`: how many screen pixels one pixel-art pixel is in the image; raise it if the pieces
come out larger than 64 pixels.) Then restart Lara; the new drawings are used automatically.

```
Draw 4 tiny PIXEL ART ACCESSORIES for a small pixel-art cat (the cat's head is only
about 24 pixel-art pixels wide), in the same style as the cat sheets: crisp 1px dark
outline, no anti-aliasing, no blur, no gradients, limited palette. Draw ONLY the
accessories, no cat, no head, no shadow.

LAYOUT RULES:
- Flat solid MAGENTA background (#ff00ff), nothing else on it.
- One single row, left to right, exactly in this order, wide empty gaps (at least
  24 px) between objects.
- NO TEXT.
- Each object seen from the side (the cat faces right), upright.

1: a red ribbon bow, about 10x7 pixel-art pixels.
2: a small golden crown with three points and tiny red gems, about 12x6.
3: a pink flower with a yellow center, about 8x8.
4: a cone-shaped party hat with blue and yellow stripes and a white pompom on top,
   about 10x11.
```
