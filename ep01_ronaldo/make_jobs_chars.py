"""Nhân vật tập 1 kênh bóng đá: Ba Bóng (dẫn), Bạn (anh mập), Ronaldo (biếm hoạ), Georgina."""
import json
BG='Full-body character on a plain light warm-grey studio background, no floor line, no props except those named, whole figure including shoes inside the frame with margin. One single figure only.'
J=[
('c_ba_bong','Character: Ba Bong, the channel narrator, Vietnamese man aged 45, 172 cm, slightly round belly, short black hair with a few grey strands, friendly round face, thick black-rimmed glasses, a warm cheeky grin, a simple green football-fan polo shirt without any logo with a red scarf around his neck, dark jeans, sneakers, holding a small black microphone at chest height. Pose: standing front three-quarter view, one hand raised in a friendly wave while the other holds the microphone.'),
('c_ban','Character: Ban, the everyman viewer, Vietnamese man aged 28, 168 cm, soft chubby belly clearly visible, messy black hair, sleepy round face with small eyes, wearing a white sleeveless undershirt and blue boxer shorts, bare feet, a small tummy that shows two folds. Pose: standing front view, both hands resting on his belly, sleepy confused expression.'),
('c_ronaldo','Character: a cartoon caricature of a world-famous Portuguese footballer aged 41, 187 cm, very muscular athletic build, tanned skin, short dark-brown hair swept up in a neat quiff, strong square jaw, thick straight eyebrows, confident smirk. Outfit: plain black fitted t-shirt and grey jogging trousers, white trainers. Pose: standing front three-quarter view, arms crossed over his chest, chin slightly raised.'),
('c_georgina','Character: a cartoon young woman aged 32, 170 cm, slim, long wavy dark-brown hair to the shoulders, warm tanned skin, elegant calm face, wearing a cream silk pyjama set (long sleeves and long trousers, fully modest), barefoot. Pose: standing front three-quarter view, hands loosely together, sleepy gentle smile.'),
]
json.dump([dict(id=i,prompt=p,refs=[],bg=BG,aspect='3:4') for i,p in J],open('jobs_chars.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
print(len(J))
