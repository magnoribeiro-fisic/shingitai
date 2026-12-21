# Bonecos 3D do app do aluno — 1 entrada por variação de exercício (pose A = início, B = fim).
# Cores seguem o doc do projeto "mapa-muscular-exercicios": forte (nível 1), claro (nível 2), sem cor.
# Gera robo-video/bonecos_app_spec.json (lido pelo workflow gerar-bonecos-app).
import json, os

BARRA_FIXA = "a horizontal steel pull-up bar held high above the head, mounted on two gray posts"
BARRA_BAIXA = "a low horizontal steel bar at hip height mounted on two short gray posts"
PARALELA = "two parallel gray dip bars at hip height"

def barra(pegada, abertura):
    mao = {"pronada": "overhand grip (palms facing AWAY from the body, knuckles toward the camera side)",
           "supinada": "UNDERHAND / CHIN-UP grip (supinated): the PALMS face TOWARD the man's face and toward the camera, the camera sees the palms and the fingers wrapping over the top of the bar toward the back; the inner forearms and the biceps face the camera; the backs of the hands and the knuckles are NOT visible from the front"}[pegada]
    larg = {"aberta": "a VERY WIDE grip: hands about 1.5 times shoulder width apart, near the ends of the bar, arms forming a wide V",
            "militar": "hands exactly at shoulder width",
            "fechada": "a CLOSE GRIP: the two hands TOUCHING each other in the exact CENTER of the bar (thumbs side by side, zero gap between the hands), NOT at shoulder width; the arms form a narrow upside-down V from the hands down to the shoulders"}[abertura]
    return mao, larg

V = []
def add(id, view, equip, A, B, forte, claro, sem, single=False):
    V.append(dict(id=id, view=view, equip=equip, A=A, B=None if single else B, forte=forte, claro=claro, sem=sem))

# ---------------- BARRA FIXA ----------------
VS = "seen from the FRONT, slightly to the side (3/4 FRONT view, the man faces the camera) so the biceps and the underhand grip (palms facing the man's face) are clearly visible, and the latissimus dorsi is visible on the sides of the torso"
VB = "seen from BEHIND, slightly to the side (3/4 back view), like the reference image"
MAPA_BARRA = {
    ("pronada", "aberta"): ("latissimus dorsi (upper/outer part) AND the whole upper back on both sides: middle and lower trapezius, rhomboids, infraspinatus, teres major and rear deltoids",
                            "biceps (medium red, clearly visible)", "forearms, neck/upper trapezius, lower back, chest"),
    ("pronada", "militar"): ("latissimus dorsi",
                             "biceps (medium red, clearly visible), brachialis/brachioradialis, rhomboids and middle trapezius between the shoulder blades, teres major",
                             "chest, front deltoids, upper trapezius, lower back"),
    ("pronada", "fechada"): ("lower latissimus dorsi AND the middle of the back between the shoulder blades (rhomboids + middle trapezius)",
                             "forearms (brachioradialis + flexors, clearly visible), biceps, brachialis",
                             "all deltoids, neck/upper trapezius, lower back"),
    ("supinada", "aberta"): ("latissimus dorsi, biceps", "brachialis", "chest, deltoids, forearms, lower back"),
    ("supinada", "militar"): ("latissimus dorsi, biceps", "brachialis", "chest, deltoids, forearms, lower back"),
    ("supinada", "fechada"): ("biceps, latissimus dorsi", "brachialis", "chest, deltoids, forearms, lower back"),
}
for (peg, ab), (fo, cl, se) in MAPA_BARRA.items():
    mao, larg = barra(peg, ab)
    add(f"barra-{peg}-{ab}", VB if peg == "pronada" else VS, BARRA_FIXA,
        f"PULL-UP, START position: dead hang from the bar with BOTH ARMS FULLY STRAIGHT, {mao}, {larg}, feet off the ground, legs straight and together, body vertical.",
        f"PULL-UP, TOP position: chin clearly ABOVE the bar, elbows bent and pulled down close to the ribs, {mao}, {larg}" + (" - the hands stay TOUCHING each other in the center of the bar exactly like in the START panel, they do NOT move apart" if ab == "fechada" else "") + ", legs straight and together, body vertical.",
        fo, cl, se)
add("barra-false-grip", VB, BARRA_FIXA,
    "FALSE GRIP HANG: hanging from the bar with arms straight, hands in FALSE GRIP (wrists bent over the top of the bar, the bar resting at the base of the palm, knuckles above the bar), hands at shoulder width, legs straight.",
    "FALSE GRIP PULL HOLD: same false grip (wrists bent over the top of the bar), body pulled up with elbows bent at about 90 degrees, legs straight.",
    "forearm flexors and wrist muscles, latissimus dorsi", "biceps, brachialis", "chest, deltoids, lower back")

# ---------------- AUSTRALIANA (remada invertida) ----------------
VA = "seen exactly from the SIDE (profile view) so it is obvious that the body hangs UNDER the bar facing up"
for peg in ("pronada", "supinada"):
    for ab in ("aberta", "militar", "fechada"):
        mao, larg = barra(peg, ab)
        if ab == "fechada": fo, cl = "middle of the back between the shoulder blades (rhomboids + middle trapezius), latissimus dorsi", "biceps, forearms, rear deltoids"
        elif peg == "supinada": fo, cl = "latissimus dorsi, biceps", "rhomboids/middle trapezius, rear deltoids"
        else: fo, cl = "middle of the back (rhomboids + middle trapezius), latissimus dorsi", "rear deltoids, biceps"
        add(f"australiana-{peg}-{ab}", VA, BARRA_BAIXA,
            f"AUSTRALIAN PULL-UP (inverted row), START: the man is UNDERNEATH the low bar, FACING UP toward the ceiling (chest and face pointing up), hanging below the bar with BOTH ARMS FULLY STRAIGHT, {mao}, {larg}; heels on the floor in front, body perfectly straight like a reverse plank from heels to head, inclined about 30 degrees; the bar is ABOVE his chest. He is NOT on top of the bar and NOT doing a push-up.",
            f"AUSTRALIAN PULL-UP (inverted row), TOP: still UNDERNEATH the bar facing up, chest pulled up TOUCHING the underside of the bar, elbows bent and pointing down/back, shoulder blades squeezed, body still perfectly straight from heels to head, heels on the floor.",
            fo, cl, "chest, front deltoids, lower back")

# ---------------- FLEXÃO ----------------
VF = "seen from the side and slightly from the front and above (3/4 front-side view), like a fitness app illustration"
FLEX = {
    "aberta": ("hands placed clearly WIDER than the shoulders, elbows flaring to about 60-70 degrees",
               "middle of the chest (sternal pectoralis), wide area", "front deltoid", "triceps, side and rear deltoids, back"),
    "militar": ("hands at shoulder width under the shoulders, elbows tucked CLOSE to the body pointing backwards",
                "triceps, front deltoid", "upper and middle chest", "side and rear deltoids, back"),
    "fechada": ("the two hands TOUCHING each other on the floor directly under the sternum (thumbs and index fingers almost forming a triangle), NOT at shoulder width",
                "triceps AND the inner chest (strip of the pectoralis next to the sternum)", "rest of the chest, front deltoid", "side and rear deltoids, back"),
}
for ab, (maos, fo, cl, se) in FLEX.items():
    add(f"flexao-{ab}", VF, "the floor only (no equipment)",
        f"PUSH-UP, TOP position: straight-arm plank on the floor, {maos}, body perfectly straight from head to heels, feet together on the toes.",
        f"PUSH-UP, BOTTOM position: same hand placement ({maos}), elbows BENT to about 90 degrees, the whole body LOWERED so the chest is only a few centimeters above the floor (much lower than in the start image), body still perfectly straight from head to heels.",
        fo, cl, se)

# ---------------- PARALELA ----------------
VP = "seen from the side and slightly from the front (3/4 front-side view)"
add("paralela", VP, PARALELA,
    "PARALLEL BAR DIP, TOP: supported on the two parallel bars with arms fully straight, torso slightly leaning forward, knees bent and ankles crossed behind, feet off the ground.",
    "PARALLEL BAR DIP, BOTTOM (deep): the body LOWERED a lot between the bars, elbows bent to 90 degrees pointing backwards, upper arms parallel to the floor, shoulders at the height of the elbows, torso leaning forward, knees bent, feet off the ground.",
    "lower chest, triceps", "front deltoid", "back, biceps")
add("paralela-barra-reta", VP, "a single horizontal straight steel bar at chest height mounted on two vertical gray posts (straight bar dip station)",
    "STRAIGHT BAR DIP, TOP: both hands on top of ONE straight horizontal bar in front of the hips, arms fully straight, body leaning forward over the bar, legs hanging slightly forward, feet off the ground.",
    "STRAIGHT BAR DIP, BOTTOM (deep): same single bar, the body LOWERED until the chest is at the height of the bar, elbows bent to 90 degrees pointing backwards, torso leaning forward, feet off the ground.",
    "triceps, lower chest", "front deltoid", "back, biceps")

# ---------------- PERNAS ----------------
VL = "seen from the side and slightly from the front (3/4 front-side view)"
add("agachamento", VL, "the floor only",
    "BODYWEIGHT SQUAT, START: standing tall, feet shoulder-width apart, arms extended forward at shoulder height.",
    "BODYWEIGHT SQUAT, BOTTOM: hips pushed back and down until thighs are parallel to the floor, knees over the toes, heels flat, chest up, arms extended forward for balance.",
    "quadriceps, gluteus maximus", "adductors, calves", "hamstrings, upper body")
add("afundo", "seen exactly from the SIDE (profile view)", "the floor only",
    "LUNGE, START: standing still in a long split stance (front foot far forward, rear foot far back on its toes), both legs straight, torso upright, hands on the hips - NOT walking.",
    "LUNGE, BOTTOM: front knee bent to 90 degrees over the ankle, back knee just above the floor, torso upright, hands on the hips.",
    "quadriceps and gluteus of the FRONT leg ONLY", "adductors and hamstrings of the front leg", "the whole REAR leg must stay completely gray (no red at all on the rear leg), upper body")
add("bulgaro", "seen exactly from the SIDE (profile view)", "a gray flat bench behind the body",
    "BULGARIAN SPLIT SQUAT, START: standing on the front leg, the top of the rear foot resting on the bench behind, torso upright, hands on the hips.",
    "BULGARIAN SPLIT SQUAT, BOTTOM: front knee bent to 90 degrees, rear knee close to the floor, rear foot still on the bench, torso upright, hands on the hips.",
    "quadriceps and gluteus of the FRONT leg ONLY", "adductors and hamstrings of the front leg", "the whole REAR leg (the one on the bench) must stay completely gray, upper body")
VG = "seen exactly from the SIDE (profile view), so the hips, knees and shoulders line is clear"
add("elevacao-pelvica", VG, "the floor only",
    "GLUTE BRIDGE, START: lying flat on the back on the floor, knees bent pointing up, both feet flat on the floor close to the glutes, arms along the body palms down. The hips and glutes are RESTING ON THE FLOOR, NOT lifted - the whole back, pelvis and glutes touch the floor.",
    "GLUTE BRIDGE, TOP: same position but the hips LIFTED high so knees, hips and shoulders form one straight diagonal line, upper back and shoulders still on the floor, both feet flat, arms on the floor. The body must not overlap itself; clear space between the hips and the floor.",
    "gluteus maximus", "hamstrings, gluteus medius", "quadriceps, lower back, abs")
add("elevacao-pelvica-uni", VG, "the floor only",
    "SINGLE-LEG GLUTE BRIDGE with the free leg STRAIGHT FORWARD, START: lying flat on the back, one knee bent with that foot flat on the floor; the OTHER leg fully STRAIGHT and extended FORWARD (pointing away from the head, toward the feet direction), held in the air in line with the thigh of the bent leg - NOT pointing up to the ceiling; hips and glutes RESTING ON THE FLOOR.",
    "SINGLE-LEG GLUTE BRIDGE, TOP: hips lifted high on the support leg so shoulders, hips and the knee form a straight line; the free leg stays STRAIGHT and extended FORWARD in line with the body (continuing the line of the support thigh), NOT raised toward the ceiling. Shoulders on the floor, arms on the floor.",
    "gluteus maximus of the SUPPORT leg (the bent one)", "hamstrings and gluteus medius of the support leg", "quadriceps, lower back, the straight free leg")
add("panturrilha", VL, "the floor only",
    "STANDING CALF RAISE, START: standing tall, feet hip-width, heels flat on the floor, hands on the hips.",
    "STANDING CALF RAISE, TOP: same, rising high on the balls of the feet / tiptoes, heels lifted, legs straight.",
    "calves (gastrocnemius)", "soleus", "everything else")
add("pontas-pes", "seen exactly from the SIDE (profile view), the shins clearly visible", "a light gray wall behind the back",
    "TIBIALIS RAISE, START: standing with the back and glutes leaning against the wall, feet about one foot-length away from the wall, both feet flat on the floor.",
    "TIBIALIS RAISE, TOP: same, toes and front of the feet LIFTED up toward the shins while the heels stay on the floor.",
    "tibialis anterior = the long thin muscle on the FRONT of the shin bone, between knee and ankle (front side of the lower leg)", "", "the CALVES on the back of the lower leg must stay completely gray, thighs, upper body")

# ---------------- ABDÔMEN / CORE ----------------
VC = "seen from the side and slightly from the front and above (3/4 front-side view) so the abdomen is visible"
add("abdominal-curtinho", VC, "the floor only",
    "CRUNCH, START: lying on the back, knees bent, feet flat, hands lightly behind the ears, head and shoulders on the floor.",
    "CRUNCH, TOP: same, head and shoulder blades lifted off the floor by curling the upper spine, lower back still on the floor, feet flat.",
    "upper rectus abdominis", "lower rectus abdominis, obliques", "hip flexors, legs")
add("abdominal-lateral", VC, "the floor only",
    "LATERAL CRUNCH (heel touches), START: lying on the back, knees bent, feet flat and a bit apart, head and shoulders slightly lifted, arms straight along the body.",
    "LATERAL CRUNCH (heel touches), END: same, shoulders lifted and the trunk bent sideways so the right hand reaches the right heel.",
    "the OBLIQUES (external obliques on the SIDES of the waist, especially the side that bends) - the obliques are the main muscle here", "a light touch on the rectus abdominis only", "the central six-pack must NOT be strong red; legs, chest")
add("lombar", "seen from the side and slightly from behind and above (3/4 rear-side view) so the lower back is visible", "NO equipment at all (no bar, no stick), only the man",
    "SUPERMAN, START: lying face down on the floor, arms straight forward overhead, legs straight, everything resting on the floor.",
    "SUPERMAN (skydiver), TOP: arms, head, chest AND both straight legs all lifted HIGH off the floor at the same time (feet and hands clearly in the air, about 25 cm up), the body forms an arched banana shape, only the belly and hips touch the floor.",
    "lower back (erector spinae)", "gluteus maximus, hamstrings, rear deltoids and upper back", "abs, chest")
add("canivete", VC, "the floor only",
    "V-UP, START: lying flat on the back, arms straight overhead on the floor, legs straight together.",
    "V-UP, TOP: body folded into a V, balancing on the glutes, straight legs and straight arms raised so the hands reach the toes.",
    "the whole rectus abdominis", "hip flexors", "chest, back")
add("remador", VC, "the floor only",
    "SIT-UP ROWER (abdominal remador), START: lying on the back, legs straight and slightly lifted off the floor, arms straight overhead.",
    "SIT-UP ROWER, END: sitting up balanced on the glutes, knees pulled into the chest, arms hugging around the knees.",
    "rectus abdominis", "hip flexors, obliques", "chest, back")
add("escalador", VF, "the floor only",
    "MOUNTAIN CLIMBER (only ONE man): straight-arm plank, hands under the shoulders, body straight, the RIGHT knee driven forward under the chest, left leg extended back.",
    "MOUNTAIN CLIMBER: same plank, now the LEFT knee driven forward under the chest, right leg extended back.",
    "lower abdominals, hip flexors", "front deltoids, quadriceps, obliques", "back")
add("prancha", VF, "the floor only",
    "FOREARM PLANK: on the forearms (elbows under the shoulders) and toes, body perfectly straight from head to heels, looking at the floor.",
    None, "rectus abdominis", "obliques, front deltoids, gluteus, quadriceps", "back, chest", single=True)
add("prancha-lateral", "seen from the FRONT, the body sideways to the camera with the belly facing the viewer", "the floor only",
    "SIDE PLANK, LOW: lying on one side supported on the bottom forearm (elbow under the shoulder), legs straight and stacked, the side of the HIP RESTING ON THE FLOOR (hips dropped down, body bent at the waist, the hip clearly touching the ground), top hand on the hip.",
    "SIDE PLANK, HIGH: same, hips LIFTED HIGH off the floor so the body is a perfectly straight line from head to feet, supported on the forearm and the side of the bottom foot, top hand on the hip.",
    "obliques of the BOTTOM side", "gluteus medius and shoulder of the bottom side", "top side, legs")
add("lsit", "seen from the side and slightly from the front (3/4 front-side view)", BARRA_FIXA,
    "HANGING L-SIT on the PULL-UP BAR: hanging from the high bar with BOTH ARMS FULLY STRAIGHT, overhand grip at shoulder width, both legs straight and together lifted HORIZONTAL in front, forming an L (90 degrees) with the torso, feet high off the ground. NOT on the floor, NOT on parallettes.",
    None, "rectus abdominis, hip flexors", "quadriceps, forearms, latissimus dorsi", "chest, lower back", single=True)

# ---------------- QUADRIL / POSTERIOR ----------------
VQ = "seen from BEHIND and slightly to the side (3/4 rear view) so the glutes of the moving leg are clearly visible"
POSTE = "a vertical gray steel post in front of the man to hold for balance"
add("extensao-quadril", VQ, POSTE,
    "STANDING HIP EXTENSION, START: standing tall, both hands holding the post in front at chest height, both feet on the floor, torso upright.",
    "STANDING HIP EXTENSION, END: still standing, one leg extended straight BACKWARDS (knee straight, foot about 40 cm off the floor behind the body), glute squeezed, torso upright and only slightly forward, the support leg straight.",
    "ONLY the buttock of the LIFTED leg: gluteus maximus, its CENTRAL/main round body", "hamstrings of the LIFTED leg only", "the OTHER buttock and the whole SUPPORT leg must stay completely gray; gluteus medius (upper outer side of the hip), lower back, upper body")
add("abducao-quadril", "seen from BEHIND (rear view) so the OUTER side of the hip of the moving leg is clearly visible", "a vertical gray steel post at the side of the man to hold for balance",
    "STANDING HIP ABDUCTION, START: standing tall, one hand holding the post at his side, legs together, torso upright.",
    "STANDING HIP ABDUCTION, END: still standing, the outer leg (away from the post) lifted STRAIGHT OUT TO THE SIDE to about 40 degrees, knee straight, toes pointing forward, torso upright (not leaning).",
    "ONLY the gluteus medius of the LIFTED leg: the fan-shaped muscle on the upper OUTER SIDE of the hip, just below the waistband, on the side of the pelvis above the hip joint", "a thin strip on the upper outer edge of the buttock of the lifted leg", "the round CENTRAL part of BOTH buttocks must stay gray (no strong red there), the other side of the body, support leg, hamstrings, lower back")
add("flexao-joelho", "seen from the SIDE and slightly from behind (3/4 rear-side view) so the back of the thighs is visible", "a light gray wall in front of the body",
    "STANDING KNEE FLEXION (standing leg curl), START: standing tall facing the wall, both hands resting on the wall at chest height, both legs straight, both feet on the floor.",
    "STANDING KNEE FLEXION, END: same upright stance; the moving leg keeps its THIGH VERTICAL, in line with the support leg (the knee points DOWN to the floor, it does NOT come forward or up); only the knee bends, bringing the HEEL BACKWARDS AND UP toward the glute, like a biceps curl with the back of the thigh; the support leg straight.",
    "HAMSTRINGS (back of the thigh) of the MOVING leg - the one that bends", "calf of the moving leg", "the SUPPORT leg must stay completely gray; quadriceps, upper body")

# ---------------- MUSCLE UP (pedido do Magno, 21/12/2026) ----------------
add("muscle-up", "seen from a 3/4 SIDE-FRONT angle (the man is turned about 45 degrees, facing the left side of the image), so the forward lean over the bar, the chest, the front of the shoulders, the triceps (back of the upper arm) and the latissimus dorsi on the side of the torso are all clearly visible",
    "a HIGH horizontal steel pull-up bar mounted on two TALL gray posts (about 2.4 m high, much taller than the man), the bar is far above the floor; the man is HIGH in the air, his feet about 1 meter ABOVE the floor and NEVER touching it",
    "MUSCLE UP, TRANSITION (the moment of passing over the bar): overhand grip at shoulder width; the man has pulled himself up explosively and is TURNING OVER the bar: his CHEST is at the height of the bar and moving OVER it, torso strongly LEANING FORWARD over the bar, head and shoulders ABOVE and IN FRONT of the bar, the ELBOWS are bent about 90 degrees and pointing BACKWARDS and UP behind him (the classic muscle up transition, like the bottom of a straight-bar dip), wrists rotating on top of the bar, legs together slightly forward, feet high off the ground.",
    "MUSCLE UP, TOP (lockout ABOVE the bar): the whole upper body is ABOVE the bar, supporting himself on STRAIGHT LOCKED arms with the hands on top of the bar at shoulder width, the bar touching the front of his hips, torso upright and slightly forward, shoulders pressed down, legs straight and together hanging BELOW the bar, feet high above the floor.",
    "latissimus dorsi (side of the back), triceps (back of the upper arm), FRONT deltoids, the WHOLE chest (lower, middle and upper pectorals)",
    "biceps, forearms, rear and side deltoids, and the abdominals ONLY in light pink (the abs must be clearly paler than the chest)",
    "legs, glutes, neck, lower back")

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(__file__), "bonecos_app_spec.json")
    json.dump(V, open(out, "w"), ensure_ascii=False, indent=1)
    print(len(V), "variações,", sum(2 if v["B"] else 1 for v in V), "imagens")
