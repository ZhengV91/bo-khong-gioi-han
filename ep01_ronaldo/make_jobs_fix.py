"""Vẽ lại s01, s28 (Bo thay Ba Bóng) và s23 (đủ 5 đứa trẻ)."""
import json
J={j['id']:j for j in json.load(open('jobs_canh.json',encoding='utf8'))}
R='art/raw/'
BO=('Bo (the attached chibi boy: brown messy hair, beige cap worn backwards, black headphones around his neck, beige hoodie; keep his cute chibi proportions and face exactly)')
out=[]
a=dict(J['s01']); a['id']='s01'
a['prompt']=f'{BO} stands in a small cosy home recording studio holding a black microphone up in one hand and waving with the other, big friendly grin; behind him a big BLANK white board, a small soundproof foam wall, a desk lamp and a laptop. Warm friendly mood. Draw the room in the same flat cartoon style as the character.'
a['refs']=[R+'bo_vui_chao.jpg']; out.append(a)
b=dict(J['s28']); b['id']='s28'
b['prompt']=f'{BO} stands in the same home recording studio waving cheerfully with one hand and holding the microphone with the other, pointing his smile at the viewer; behind him a big blank white board with a large cartoon question mark and a simple red subscribe-button shape (blank, no text) and a bell icon. Friendly closing mood. Same flat cartoon style as the character.'
b['refs']=[R+'bo_chi_nguoi_xem.jpg']; out.append(b)
c=dict(J['s23']); c['id']='s23'
c['prompt']=c['prompt'].replace('and five small cartoon children aged 2 to 12 with dark-brown hair in casual pyjamas run out','and EXACTLY FIVE small cartoon children aged 2 to 12 with dark-brown hair in casual pyjamas (count them: four running down the steps toward him plus the smallest one holding the woman\'s hand in the doorway) run out')
assert 'EXACTLY FIVE' in c['prompt']
out.append(c)
json.dump(out,open('jobs_fix.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
print(len(out))
