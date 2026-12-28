"""Bộ biểu cảm của Bo (nhân vật đại diện kênh Bo Không Giới Hạn). Nền xanh #0000FF để tách nền, nửa người."""
import json
REF='art/ref/bo_ref.jpg'
BG='Bust shot (head, shoulders and both hands if used) of ONE single character on a perfectly flat solid pure blue background (#0000FF): no floor, no shadow, no props except those named, no text anywhere except the small BO and star mark on the cap, whole head and shoulders inside the frame with margin.'
BASE='Character: Bo, the cheerful chibi boy mascot of a football storytelling channel, EXACTLY the same character and art style as the attached image: same cute chibi proportions, same face, brown messy hair, beige cap worn backwards with a small "BO" and star mark, black headphones around his neck with a yellow star, beige hoodie, thick clean outlines, soft cel shading, vivid colours. Do NOT draw the backpack, the Japan background, the title logo or the plane. '
E=[
('bo_vui_chao','Expression: greeting. Big open happy smile, eyes closed into happy arcs, one hand raised high waving hello, other hand down.'),
('bo_dong_vui','Expression: calm happy talking. Mouth CLOSED in a gentle smile, eyes open and bright, hands down, relaxed.'),
('bo_vui_mo','Expression: happy talking. Mouth OPEN in a mid-sentence smile showing a little tongue, eyes open and bright, both hands slightly raised as if explaining.'),
('bo_soc','Expression: SHOCK. Eyes wide and tiny pupils, mouth wide open in a round O, eyebrows high, both hands on cheeks, small sweat drops flying.'),
('bo_hao_hung','Expression: EXCITED. Star-shaped sparkling eyes, huge open grin, one fist pumped up in the air, small yellow motion marks.'),
('bo_tinh_nghich','Expression: MISCHIEVOUS. One eye winking, sly smirk, one eyebrow raised, finger raised as if saying a secret.'),
('bo_cuoi_pha','Expression: LAUGHING out loud. Eyes squeezed shut with tears of joy, mouth wide open, one hand slapping his knee-level or holding his belly.'),
('bo_thuong_buon','Expression: touched and a little sad. Eyes teary and shiny, small trembling smile, eyebrows tilted up in the middle, hands pressed to his chest.'),
('bo_suy_nghi','Expression: THINKING. One hand on chin, eyes looking up to the side, mouth small and pursed, a tiny question mark floating above.'),
('bo_ngan_ngam','Expression: awkward / speechless. Half-closed deadpan eyes, a flat wavy mouth, a big sweat drop on the side of his head, one hand scratching the back of his head.'),
('bo_kham_phuc','Expression: ADMIRING. Sparkling eyes with tiny stars, mouth open in a soft wow, giving a big thumbs-up with one hand.'),
('bo_them','Expression: HUNGRY. Eyes sparkling, a tiny drool drop at the corner of the open mouth, tongue licking his lips, hands rubbing his stomach.'),
('bo_chi_nguoi_xem','Expression: asking the audience. Friendly big smile, one eyebrow slightly raised, one hand pointing straight at the viewer, the other hand cupped to his ear.'),
]
J=[dict(id=i,prompt=BASE+p+' '+BG,refs=[REF],aspect='3:4',no_style=True) for i,p in E]
json.dump(J,open('jobs_bo.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
print(len(J))
