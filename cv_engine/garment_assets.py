import os
import cv2
import numpy as np

CATALOG = [
    {"id":"noir_tee","name":"Noir Essential Tee","category":"Casual","file":"noir_tee.png",
     "color":(42,43,48),"accent":(190,185,170),"style":"tee"},
    {"id":"cobalt_polo","name":"Cobalt Knit Polo","category":"Smart casual","file":"cobalt_polo.png",
     "color":(165,86,38),"accent":(238,226,205),"style":"polo"},
    {"id":"sage_overshirt","name":"Sage Tech Overshirt","category":"Outerwear","file":"sage_overshirt.png",
     "color":(118,138,108),"accent":(220,220,195),"style":"jacket"},
    {"id":"crimson_hoodie","name":"Crimson Street Hoodie","category":"Streetwear","file":"crimson_hoodie.png",
     "color":(58,52,168),"accent":(232,230,235),"style":"hoodie"},
]

def draw_garment(path, color, accent, style):
    w, h = 500, 600
    img = np.zeros((h,w,4), np.uint8)
    if style in ("jacket","hoodie"):
        poly = np.array([[175,45],[325,45],[465,115],[490,340],[420,355],
                         [385,215],[395,565],[105,565],[115,215],[80,355],
                         [10,340],[35,115]], np.int32)
    else:
        poly = np.array([[175,45],[325,45],[465,120],[485,255],[395,275],
                         [380,210],[385,560],[115,560],[120,210],[105,275],
                         [15,255],[35,120]], np.int32)
    cv2.fillPoly(img,[poly],(*color,245))
    # Subtle fabric shading and a clean contour.
    grad = np.abs(np.linspace(-16,16,w,dtype=np.float32))*-.65
    mask = img[:,:,3] > 0
    for c in range(3):
        img[:,:,c] = np.where(mask, np.clip(img[:,:,c].astype(np.float32)+grad[None,:],0,255),0)
    cv2.ellipse(img,(250,48),(62,40),0,0,180,(0,0,0,0),-1)
    cv2.ellipse(img,(250,48),(64,42),0,10,170,(*accent,255),4)
    if style == "jacket":
        cv2.line(img,(250,88),(250,562),(*accent,255),4)
        cv2.rectangle(img,(145,230),(220,300),(*accent,255),2)
        cv2.rectangle(img,(280,230),(355,300),(*accent,255),2)
    elif style == "polo":
        cv2.line(img,(250,88),(250,195),(*accent,255),5)
        for y in (120,150,180): cv2.circle(img,(250,y),4,(245,245,245,255),-1)
    elif style == "hoodie":
        cv2.line(img,(225,86),(225,200),(*accent,255),4)
        cv2.line(img,(275,86),(275,200),(*accent,255),4)
        pocket = np.array([[165,390],[335,390],[355,515],[145,515]],np.int32)
        cv2.polylines(img,[pocket],True,(*accent,220),3)
    cv2.polylines(img,[poly],True,(*accent,255),2,cv2.LINE_AA)
    cv2.imwrite(path,img)

def ensure_sample_garments(garments_dir):
    os.makedirs(garments_dir,exist_ok=True)
    for item in CATALOG:
        path=os.path.join(garments_dir,item["file"])
        if not os.path.exists(path):
            draw_garment(path,item["color"],item["accent"],item["style"])
    return [{"id":x["id"],"name":x["name"],"category":x["category"],
             "file":x["file"],"thumbnail":"/static/garments/"+x["file"]} for x in CATALOG]
