"""Bản 2 (25/12): nhà CR7 siêu sang + ăn mừng Siuuu + Bo thay Ba Bóng (s01, s28)."""
import json
J={j['id']:j for j in json.load(open('jobs_canh.json',encoding='utf8'))}
R='art/raw/'
RON='the cartoon footballer (the attached tanned muscular man with a swept-up quiff)'
GEO='the woman (the attached long-haired woman)'
NO=' No logos, no brand marks, no text.'
BED=('an ultra-luxurious billionaire mega-mansion master suite: double-height ceiling with a crystal chandelier, a giant king bed with a gold-trimmed velvet headboard and white silk bedding, polished marble floor with gold inlay, '
     'a floor-to-ceiling glass wall showing an infinity pool, palm trees and the sea at sunrise, a glass cabinet full of golden trophies, designer furniture and gold accents')
BATH='a palatial marble bathroom suite: a giant gold-framed mirror, twin gold faucets on a black marble double vanity, a freestanding bathtub, a chandelier, gold accents, a glimpse of the huge luxurious bedroom behind'
DINE='a grand mansion dining hall: a very long polished marble table, a huge crystal chandelier, tall arched windows overlooking a garden fountain and palm trees, gold-rimmed tableware, a silver serving trolley'
GYM='a private mega-gym inside a mansion: a floor-to-ceiling glass wall overlooking an infinity pool and palm trees, gold-and-black designer equipment, polished marble floor, a glass case of golden trophies, a row of supercars (no plates, no logos) visible in a glass garage behind'
SPA='a private home spa and recovery suite in a mansion: marble walls, gold accents, a heated plunge pool, candles, a huge window with a pool and palm trees outside'
OUT='an enormous white-and-gold mega-mansion at night: tall columns, a grand lit fountain in the driveway, a row of supercars (no plates, no logos), palm trees, warm glowing windows, a grand double door'
LIV='a palatial double-height living room: a crystal chandelier, huge cream designer sofas, a marble fireplace, a grand piano, floor-to-ceiling windows with a night view of an illuminated pool, golden trophies on shelves, gold accents'
P={
's03':f'{BATH}. {RON} stands in front of the giant mirror lifting his black t-shirt to show a clear six-pack, tanned skin, shocked wide eyes, jaw dropped; the mirror shows the same man.',
's04':f'{BED}. {GEO} sleeps peacefully on the huge bed under cream silk covers. {RON} stands next to the bed in grey pyjama trousers and a plain black t-shirt, frozen with his eyes wide open and tiny pupils, a sweat drop on his forehead.',
's05':f'Close medium shot. {RON} holds a smartphone up to his own face; the phone screen glows green with a big tick mark and a face-scan frame; his eyes sparkle and his mouth forms a happy shout. Behind him, softly detailed, {BED}.',
's07':f'{RON} points one finger up and wags it in front of the viewer with a knowing smirk. Behind him a big round gold analog wall clock showing exactly 6 o\'clock, in {BED}.',
's09':f'{RON} in a grey sleeveless gym top and black shorts lifts a heavy barbell overhead in {GYM}; sweat drops; on the floor beside him a tiny toy-sized red sports car with a small cartoon dripping oil can (a funny image of a racing car that forgot an oil change).',
's10':f'{DINE}. {RON} in a plain white t-shirt sits at the end of the long table looking at a thought bubble above him containing four crossed-out dream foods: a big burger, a bowl of french fries, a bottle of cola (blank label), a steaming bowl of Vietnamese pho. Each item has a big red X over it. He looks longingly.',
's11':f'{DINE}. {RON} in a plain white t-shirt sits at the table eating a very healthy plate: two boiled eggs, a piece of grilled fish, lean chicken, green vegetables, fruit slices, plus a tall glass of plain water. His face is slightly sad but disciplined.',
's13':f'{RON} lies face down on a massage table in {SPA}, two physiotherapists in white polo shirts (blank) massage his legs and back. Calm mood, soft light.',
's15':f'{RON} sits alone on a bench in {GYM}, at golden hour, elbows on knees, looking thoughtful and calm, a sports bag next to him; a subtle light-bulb of understanding above his head.',
's21':f'Big football stadium at night, full of tens of thousands of cheering fans with blank banners. {RON} in a plain red football jersey with a white number 7 on the chest (no logo, no badge), white shorts, red socks, performs his famous goal celebration: he has just landed from a jump and spin, feet wide apart, both arms stretched straight down and slightly back at his sides, chest out, chin up, mouth wide open shouting; the ball rests in the net behind him; the crowd roars, stadium lights glowing, small yellow burst lines around him.',
's23':f'Night, entrance of {OUT}. {GEO} stands in the grand doorway with open arms, and EXACTLY FIVE small cartoon children aged 2 to 12 with dark-brown hair in casual pyjamas (count them: four running down the steps toward him plus the smallest one holding the woman\'s hand in the doorway) run out to hug {RON} who is crouching with open arms and a warm tired smile; he wears his black t-shirt and grey trousers.',
's24':f'{LIV}. {RON} in a plain black t-shirt sits on a huge sofa hugging two small children, {GEO} sits beside him in cream pyjamas, the other three children sleep on cushions on the thick carpet; he looks soft and dreamy, eyes half-closed. Warm lamp light.',
's25':f'Night. {RON} lies in the giant gold-trimmed king bed of {BED} (night version, moonlit pool outside the glass wall) in grey pyjamas, looking up at the ceiling with a calm thoughtful face; above him a dream-style bubble showing a wall calendar with many pages flying off like leaves and a tiny dumbbell.',
}
out=[]
for k,p in P.items():
    j=dict(J[k]); j['prompt']=p+NO+(' Keep the characters exactly as in the attached images: same face, hair, skin tone and body.' if j.get('refs') else ''); out.append(j)
BO=('Bo (the attached chibi boy: brown messy hair, beige cap worn backwards, black headphones around his neck, beige hoodie; keep his cute chibi proportions and face exactly)')
a=dict(J['s01']); a['prompt']=f'{BO} stands in a small cosy home recording studio holding a black microphone up in one hand and waving with the other, big friendly grin; behind him a big BLANK white board, a small soundproof foam wall, a desk lamp and a laptop. Warm friendly mood. Same flat cartoon style as the character.'; a['refs']=[R+'bo_vui_chao.jpg']; out.append(a)
b=dict(J['s28']); b['prompt']=f'{BO} stands in the same home recording studio waving cheerfully with one hand and holding the microphone with the other, smiling at the viewer; behind him a big blank white board with a large cartoon question mark and a simple red subscribe-button shape (blank, no text) and a bell icon. Friendly closing mood. Same flat cartoon style as the character.'; b['refs']=[R+'bo_chi_nguoi_xem.jpg']; out.append(b)
json.dump(out,open('jobs_v2.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
print(len(out),[j['id'] for j in out])
