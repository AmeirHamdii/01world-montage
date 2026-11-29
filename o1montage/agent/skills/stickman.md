# Stickman skill

DEFAULT: OFF. The stickman is never mandatory on any reel. Leave `stickman` empty unless the user asked for it, or the idea clearly needs it (an action or joke the footage cannot show). When in doubt, leave it out.

A stickman is optional. Use it only when the idea is an explainer, a joke, a how-to or a story with an action that the footage cannot show. Never use it on interviews or serious testimonials, and never to depict prophets or religious figures. For most reels leave `stickman` empty.

Format of the `stickman` field: comma separated commands, each is an action, optional seconds, optional left/right, optional expression, optional `say "text"` bubble.
Actions: walk, run, jump, wave, dance, punch, kick, celebrate, sit, bow, think, clap, point, shrug, fall (Arabic names work too: يمشي، يجري، يقفز، يسلم، يرقص...).
Expressions: happy, sad, angry, surprised, neutral.

Rules:
- Total 4 to 10 seconds. It loops over the reel, so keep it simple.
- At most 2 speech bubbles, each 1 to 4 words, in the reel language. Arabic bubbles must be spelled correctly.
- Put the character low in the frame so it never covers captions or the speaker's face.
- Example: `walk 2 right, surprised think 1.5, happy celebrate 2 say "تمام!"`
