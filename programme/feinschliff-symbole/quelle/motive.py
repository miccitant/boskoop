"""Die Motive des Feinschliff-Satzes. Jede Funktion gibt ein fertiges SVG zurueck.
Regeln: ruhige glatte Formen, weisser Gegenstand auf klarer Farbe, wenige Farben, und genau ein scharfes Pixel."""
import math
from form import *

MOTIVE = {}


def motiv(kachel=None):
    def deko(f):
        def bauen(*a):
            b = Bild(kachel)
            f(b, *a)
            return b.svg()
        MOTIVE[f.__name__.replace('__', '-')] = bauen
        return bauen
    return deko


def zeilen(x, y, breiten, abstand, farbe=HELLGRAU, dicke=16):
    return ''.join(rund(x, y + i * abstand, b, dicke, dicke / 2, farbe) for i, b in enumerate(breiten))


def apfel(cx, cy, k):
    """roter Apfel mit Stiel und Blatt, Mitte und Massstab"""
    return g(pfad('M256 158C224 122 132 126 128 222C125 306 180 392 256 392C332 392 387 306 384 222C380 126 288 122 256 158Z', 'url(#rot)')
             + strich('M256 164C256 138 262 118 274 102', '#7a3b1d', 15)
             + pfad('M276 138C286 92 330 76 378 84C374 130 326 156 276 138Z', '#bff09a'),
             transform='translate(%s %s) scale(%s) translate(-256 -250)' % (cx, cy, k))


ROTVERLAUF = verlauf('rot', (0, '#ff6b62'), (1, '#ec2b3d'))


# ------------------------------------------------------------------ die ersten acht (von Michael ausgesucht)
@motiv(('#ffdc4a', '#ffc21f'))
def spuernase(b):
    b.d(verlauf('b', (0, '#ffc53a'), (1, '#ff9f1c')), verlauf('gl', (0, '#1b1b1d'), (1, '#55555c')))
    L = 'M84 156H238C246 156 250 162 249 170C244 236 218 272 164 272C108 272 84 232 78 170C77 162 78 156 84 156Z'
    b.d('<clipPath id="n"><path d="%s"/></clipPath>' % L)
    glanz = g(pfad('M182 140L236 140L150 290L96 290Z', '#fff', opacity='.13'), clip_path='url(#n)')
    b += rund(256, 28, 228, 456, 0, 'url(#b)')
    b += pfad('M256 256C262 296 306 322 304 346C302 366 276 368 256 364Z', '#f2542d')
    b += strich('M150 376C186 428 318 432 372 362', TINTE, 22)
    b.hoch(rund(20, 144, 472, 34, 0, '#1b1b1d') + pfad(L, 'url(#gl)') + g(pfad(L, 'url(#gl)'), transform='matrix(-1 0 0 1 512 0)'))
    b += glanz + g(glanz, transform='translate(184 0)') + pixel(112, 180, '#ffffff')


@motiv(GRUEN)
def programme(b):
    b.d(ROTVERLAUF, '<clipPath id="w"><path d="M106 322H406L384 410C380 426 368 434 352 434H160C144 434 132 426 128 410Z"/></clipPath>')
    b.hoch(apfel(256, 250, 1))
    b.hoch(g(rund(90, 310, 332, 140, 0, '#93cf98') + geflecht(100, 410, 354, 3, 34, 52, '#ffffff', '#ddf3de', 25), clip_path='url(#w)')
           + rund(84, 296, 344, 42, 21, 'url(#c)'))
    b += pixel(158, 78, PGELB)


@motiv(ROT)
def mail(b):
    b.d('<clipPath id="u"><rect x="80" y="138" width="352" height="240" rx="34"/></clipPath>', schatten('f', 5, 7, .24))
    b.hoch(rund(80, 138, 352, 240, 34, 'url(#c)'))
    b += g(strich('M84 372L214 252M428 372L298 252', '#dcdce1', 7)
           + pfad('M70 120H442V152L276 292C264 302 248 302 236 292L70 152Z', '#ffffff', filter='url(#f)'), clip_path='url(#u)')
    b += pixel(234, 262, '#2b7bf3')


@motiv(BLAU)
def browser(b):
    b += '<circle cx="256" cy="256" r="178" fill="none" stroke="#fff" stroke-width="13" opacity=".5"/>'
    b.hoch(windrose(256, 256, 192, 112, 32, '#ffffff', '#c9dcfb', '#ffd84a', '#ffb01f', 20))
    b += pixel(234, 234, PROT)


@motiv(('#ffffff', '#f0f0f2'))
def kalender(b, tag=22):
    b.d(verlauf('h', (0, ORANGE[0]), (1, ORANGE[1])))
    b += rund(28, 28, 456, 112, 0, 'url(#h)') + rund(28, 140, 456, 5, 0, '#000', opacity='.10')
    b += ziffern(str(tag), 186, 256, 372)
    b += rund(150, 62, 22, 44, 11, '#b54c00') + rund(340, 62, 22, 44, 11, '#b54c00') + pixel(238, 402, PORANGE, 36)


@motiv(WEISS)
def einstellungen(b):
    b.d(verlauf('z', (0, '#a3a3ab'), (1, '#5a5a62')))
    b.hoch(pfad(zahnrad(256, 256, 146, 22, 9) + 'M256 190A66 66 0 1 0 256 322A66 66 0 1 0 256 190Z', 'url(#z)', fill_rule='evenodd'))
    b += '<circle cx="256" cy="256" r="104" fill="none" stroke="#c9c9cf" stroke-width="7"/>' + pixel(234, 234, PBLAU)


@motiv(SCHWARZ)
def terminal(b):
    b.hoch(strich('M128 168L222 256L128 344', '#f8f8f9', 46))
    b += pixel(284, 322, PGRUEN, 48)


def _korb(b, voll):
    b.defs[0] = schatten('s', 8, 10, .3)
    b.d(verlauf('m', (0, '#ffffff'), (.35, '#e4e4e8'), (1, '#a9a9b1'), quer=True), verlauf('q', (0, '#ffffff'), (1, '#dcdce1')))
    o = ''
    if voll:
        o += pfad('M128 140L142 84L196 58L240 78L262 140Z', '#ffffff') + pfad('M142 84L190 100L196 58ZM190 100L240 78L228 140Z', '#dfdfe4')
        o += pfad('M300 140L322 76L368 72L392 108L386 140Z', '#ffffff') + pfad('M322 76L350 110L392 108L386 140H336Z', '#d9d9df')
        o += pixel(252, 66, PBLAU, 52)
    else:
        o += pixel(272, 82, PBLAU, 52)
    o += pfad('M122 150H390L364 424C361 446 347 458 326 458H186C165 458 151 446 148 424Z', 'url(#m)')
    o += ''.join(strich('M%s 216L%s 396' % q, '#8b8b94', 20) for q in ((190, 202), (256, 256), (322, 310)))
    b.hoch(o + rund(94, 116, 324, 48, 24, 'url(#q)'))


@motiv()
def papierkorb(b):
    _korb(b, False)


@motiv()
def papierkorb__voll(b):
    _korb(b, True)


# ------------------------------------------------------------------ Programme
@motiv(('#ffffff', '#ececef'))
def aktivitaet(b):
    b += ''.join(rund(28, y, 456, 5, 0, '#e3e3e8') for y in (142, 254, 366))
    b.d(verlauf('p', (0, '#ff6b62'), (1, '#e62c3c')))
    b.hoch(strich('M84 278H158L206 150L282 380L330 278H376', '#ee3445', 32))
    b += pixel(392, 256, PBLAU)


@motiv(TUERKIS)
def aktualisierung(b):
    a = math.radians(-38)
    x, y = 256 + 112 * math.cos(a), 256 + 112 * math.sin(a)
    b.hoch(strich('M%s %sA112 112 0 1 1 256 144' % (r(256 + 112 * math.cos(math.radians(8))), r(256 + 112 * math.sin(math.radians(8)))), '#ffffff', 44)
           + pfad('M250 76L352 138C360 143 360 153 352 158L250 214C242 218 234 213 234 205V85C234 76 242 71 250 76Z', '#ffffff'))
    b += pixel(234, 234, PGELB)


@motiv(BLAU)
def appladen(b):
    b.hoch(rund(108, 210, 296, 206, 22, 'url(#c)'))
    b += rund(280, 278, 84, 138, 12, '#2f68ec') + kreis(350, 350, 7, '#fff') + rund(144, 278, 104, 82, 12, '#cfe3fb')
    m = ''
    for i in range(5):
        x0, x1, u0, u1 = 116 + i * 56, 172 + i * 56, 82 + i * 69.6, 151.6 + i * 69.6
        m += pfad('M%s 112H%sL%s 216A34.8 34.8 0 0 1 %s 216Z' % (x0, x1, r(u1), r(u0)), ('#f0384a', '#ffffff')[i % 2])
    b.hoch(m)
    b += pixel(174, 297, PGELB)


@motiv(WEISS)
def archiv(b):
    b.d(verlauf('k1', (0, '#dda066'), (1, '#b87840')), verlauf('k2', (0, '#f3c08a'), (1, '#dc9c5f')))
    b.hoch(rund(108, 196, 296, 206, 26, 'url(#k1)'))
    b.hoch(rund(84, 118, 344, 92, 26, 'url(#k2)'))
    b += rund(206, 262, 100, 30, 15, '#8a5526') + pixel(234, 142, PBLAU)


@motiv(GRAU)
def bildschirmfoto(b):
    b.d(verlauf('o', (0, '#26263a'), (1, '#4a52b8')))
    b.hoch(pfad('M196 176L212 142C217 132 224 128 236 128H276C288 128 295 132 300 142L316 176H384C412 176 428 192 428 220V340C428 368 412 384 384 384H128C100 384 84 368 84 340V220C84 192 100 176 128 176Z', 'url(#c)'))
    b += kreis(256, 278, 80, '#d5d5db') + kreis(256, 278, 64, 'url(#o)') + kreis(234, 254, 15, '#fff', opacity='.55')
    b += pixel(362, 202, PGELB, 36)


def taube():
    """Brieftaube im Flug; der Schnabel ist das Pixel"""
    return (pfad('M398 196C396 156 368 134 334 136C300 138 280 162 272 194C258 232 214 246 166 242L74 226C66 225 62 232 66 239C98 298 158 380 262 380C346 380 390 318 390 258C390 236 396 216 398 196Z', '#ffffff')
            + pfad('M306 268C284 184 224 118 138 94C129 91 122 97 123 106C130 194 166 272 236 312C274 330 314 306 306 268Z', '#d8ecfb')
            + pfad('M306 268C284 184 224 118 138 94C129 91 122 97 123 106C160 176 212 244 306 268Z', '#ffffff')
            + kreis(348, 184, 10, TINTE))


@motiv(HIMMEL)
def teilen(b):
    b.hoch(taube())
    b += pixel(394, 178, PORANGE)


@motiv(HIMMEL)
def brieftaube__iphone(b):
    b.hoch(g(taube(), transform='translate(26 6) scale(.78)'))
    b += pixel(334, 145, PORANGE, 40)
    b.d(verlauf('sch', (0, '#8794fa'), (1, '#4440da')))
    b.hoch(rund(296, 246, 116, 206, 28, TINTE) + rund(306, 256, 96, 186, 19, 'url(#sch)') + rund(338, 264, 32, 9, 4.5, TINTE))


@motiv(VIOLETT)
def suche(b):
    b.hoch(strich('M302 302L384 384', '#ffffff', 52) + '<circle cx="222" cy="222" r="104" fill="none" stroke="#fff" stroke-width="38"/>')
    b += kreis(222, 222, 86, '#fff', opacity='.2') + strich('M164 214C168 188 186 170 210 166', '#fff', 11, opacity='.75')
    b += pixel(204, 206, PGELB)


@motiv(PINK)
def fotobox(b):
    o = rund(170, 58, 172, 396, 16, 'url(#c)')
    for i, (f, mund) in enumerate((('#ffd84a', 'M-22 12C-12 28 12 28 22 12'), ('#74d4f5', 'M-16 20C-8 8 8 8 16 20'), ('#a6e88a', 'M-20 14H20'))):
        y = 76 + i * 122
        o += rund(188, y, 136, 110, 10, f) + g(kreis(-20, -14, 9, TINTE) + (kreis(20, -14, 9, TINTE) if i != 2 else strich('M11 -14H29', TINTE, 8)) + strich(mund, TINTE, 9), transform='translate(256 %s)' % (y + 55))
    b.hoch(g(o, transform='rotate(-7 256 256)'))
    b += pixel(384, 98, PGELB)


@motiv(TANNE)
def kino(b):
    # Sofa von vorn: Lehne, Sitz, Armlehnen, Beine; das Pixel ist das Kissen
    b.d(verlauf('sl', (0, '#ffffff'), (1, '#dfeae4')), verlauf('sa', (0, '#ffffff'), (1, '#c9dad1')))
    b.hoch(rund(142, 364, 26, 40, 10, '#1d3b30') + rund(344, 364, 26, 40, 10, '#1d3b30')
           + rund(116, 134, 280, 200, 54, 'url(#sl)'))
    b += strich('M256 152V262', '#b7cdc1', 7)
    b.hoch(rund(120, 262, 272, 112, 26, 'url(#sa)') + rund(74, 214, 82, 164, 38, '#ffffff') + rund(356, 214, 82, 164, 38, '#ffffff'))
    b += pixel(292, 210, PORANGE, 56)


@motiv(TANNE)
def sammelalbum(b):
    b.d(verlauf('hi', (0, '#74bdf5'), (1, '#d8efff')), '<clipPath id="sc"><rect x="184" y="152" width="196" height="152"/></clipPath>')
    b.hoch(rund(108, 92, 316, 328, 26, 'url(#c)'))
    b += g(rund(184, 152, 196, 152, 0, 'url(#hi)') + pfad('M170 304L244 216L296 276L328 244L396 312V320H170Z', '#3aa655'), clip_path='url(#sc)')
    for x, y, sx, sy in ((176, 144, 1, 1), (388, 144, -1, 1), (176, 312, 1, -1), (388, 312, -1, -1)):
        b += pfad('M%d %dh%dL%d %dZ' % (x, y, 38 * sx, x, y + 38 * sy), TINTE)
    b += zeilen(184, 346, (196, 120), 32, HELLGRAU, 14)
    for y in (150, 256, 362):
        b += strich('M92 %dH136' % y, '#8a8a93', 16)
    b += pixel(318, 172, PGELB, 36)


@motiv(INDIGO)
def knopfpresse(b):
    b.d(verlauf('st', (0, '#8f94a6'), (.5, '#f4f5f9'), (1, '#8f94a6'), quer=True), verlauf('pl', (0, '#ffffff'), (1, '#c9ccd9')))
    b += rund(224, 28, 64, 118, 0, 'url(#st)')
    b.hoch(rund(120, 134, 272, 54, 22, 'url(#pl)'))
    b.hoch(kreis(256, 332, 118, 'url(#c)'))
    b += kreis(256, 332, 88, 'none', stroke='#dcdce3', stroke_width='10')
    for x, y in ((222, 298), (290, 298), (222, 366)):
        b += kreis(x, y, 19, '#4a4fc4')
    b += pixel(290 - 19, 366 - 19, PGELB, 38)


@motiv(TUERKIS)
def fotos(b):
    b += strich('M256 250V470', '#ffffff', 18, opacity='.9')
    o = ''
    for i in range(4):
        h, t = (('#ffffff', '#cfe9ea'), ('#ffd84a', '#ffb01f'))[i % 2]
        o += g(pfad('M0 0V-138C0 -150 8 -154 18 -150C76 -130 118 -86 126 -28C127 -20 120 -16 112 -18Z', h) + pfad('M0 0L112 -18C120 -16 127 -20 126 -28C122 -56 110 -82 92 -102Z', t), transform='rotate(%d)' % (i * 90))
    b.hoch(g(o, transform='translate(256 228) rotate(-14)'))
    b += pixel(234, 206, PROT)


@motiv(GRUEN)
def iphone__fotos(b):
    b.d(verlauf('hi', (0, '#74bdf5'), (1, '#d8efff')), '<clipPath id="sc"><rect x="184" y="92" width="144" height="328" rx="26"/></clipPath>')
    b.hoch(rund(170, 78, 172, 356, 40, TINTE))
    b += g(rund(184, 92, 144, 328, 0, 'url(#hi)') + pfad('M170 340L232 244L286 330L312 296L350 350V430H170Z', '#3aa655') + pfad('M170 372C220 340 270 392 350 352V430H170Z', '#237a45'), clip_path='url(#sc)')
    b += rund(228, 104, 56, 15, 7.5, TINTE) + pixel(258, 158, PGELB, 40)


@motiv(BRAUN)
def kontakte(b):
    b.hoch(rund(76, 136, 360, 240, 34, 'url(#c)'))
    b.d(verlauf('p', (0, '#d79a5f'), (1, '#b06c34')))
    b += kreis(172, 222, 40, 'url(#p)') + pfad('M100 334C100 292 132 274 172 274C212 274 244 292 244 334C244 340 240 344 234 344H110C104 344 100 340 100 334Z', 'url(#p)')
    b += zeilen(278, 192, (122, 122, 0), 42) + pixel(278, 290, PBLAU)


@motiv(NACHT)
def missioncontrol(b):
    o = ''
    for x, y, w, h in ((80, 96, 190, 144), (290, 116, 142, 124), (80, 260, 142, 136), (242, 260, 190, 156)):
        o += rund(x, y, w, h, 18, 'url(#c)') + pfad('M%s %sV%sA18 18 0 0 1 %s %sH%sA18 18 0 0 1 %s %sV%sZ' % (x, y + 28, y + 18, x + 18, y, x + w - 18, x + w, y + 18, y + 28), '#c3c6de')
    b.hoch(o)
    b += pixel(315, 330, PORANGE)


@motiv(VIOLETT)
def musik(b):
    b.d(verlauf('v', (0, '#3a3a3d'), (1, '#0b0b0c')), verlauf('e', (0, '#ff94c0'), (1, '#ee4287')))
    b.hoch(kreis(236, 270, 168, 'url(#v)'))
    b += ''.join('<circle cx="236" cy="270" r="%d" fill="none" stroke="#fff" stroke-width="4" opacity=".13"/>' % q for q in (144, 120, 96))
    b += pfad('M236 270L126 160A156 156 0 0 1 196 119Z', '#fff', opacity='.10') + pfad('M236 270L346 380A156 156 0 0 1 276 421Z', '#fff', opacity='.10')
    b += kreis(236, 270, 66, 'url(#e)') + pixel(218, 252, '#ffffff', 36)
    b.hoch(kreis(410, 104, 30, 'url(#c)') + strich('M410 104L400 250L336 318', '#f5f5f7', 18) + strich('M346 308L318 336', '#c9c9cf', 32))


@motiv(HIMMEL)
def notizen(b):
    b.d(verlauf('n', (0, '#ffe36a'), (1, '#ffc727')))
    b.hoch(pfad('M112 104H400C408 104 412 108 412 116V318L322 408H112C104 408 100 404 100 396V116C100 108 104 104 112 104Z', 'url(#n)'))
    b += pfad('M412 318L322 408V336C322 324 328 318 340 318Z', '#e79f0c') + zeilen(144, 208, (224, 224, 132), 52, '#d99a12') + pixel(234, 122, PROT)


@motiv(TUERKIS)
def zettel(b):
    b.d(verlauf('ka', (0, '#ffb257'), (1, '#f0812a')))
    b.hoch(g(rund(150, 84, 212, 220, 16, '#ffe36a'), transform='rotate(5 256 194)'))
    b.hoch(rund(142, 104, 228, 220, 16, 'url(#c)'))
    b += zeilen(172, 138, (150, 168, 110), 40) + pixel(326, 118, PROT, 30)
    b.hoch(pfad('M92 262H196C204 262 208 266 211 272L216 282C219 288 223 292 231 292H281C289 292 293 288 296 282L301 272C304 266 308 262 316 262H420C432 262 438 270 436 280L416 408C414 420 406 428 394 428H118C106 428 98 420 96 408L76 280C74 270 80 262 92 262Z', 'url(#ka)'))


@motiv(SCHIEFER)
def passwoerter(b):
    b.hoch(pfad('M168 164A92 92 0 1 0 254 288H292L318 314L346 286L374 314L436 258C440 254 440 250 436 246L420 230C416 226 412 224 406 224H254A92 92 0 0 0 168 164Z', 'url(#c)'))
    b += pixel(126, 234, PGELB)


@motiv(('#c4ecff', '#6fc0f4'))
def pfluecker(b):
    b.d(ROTVERLAUF, verlauf('kr', (0, '#74d86f'), (1, '#2f9d43')))
    b += pfad('M0 436C120 396 392 396 512 436V512H0Z', '#5cc254')
    b.hoch(pfad('M232 280H280L290 424C290 432 286 436 278 436H234C226 436 222 432 222 424Z', '#9a5a2c')
           + pfad('M256 76C308 60 356 92 360 136C410 146 430 196 406 236C390 284 332 300 292 282C270 302 238 302 216 282C170 298 118 282 106 234C82 194 104 146 152 136C158 92 206 60 256 76Z', 'url(#kr)'))
    b += ''.join(kreis(x, y, 25, 'url(#rot)') for x, y in ((190, 158), (296, 136), (248, 226), (352, 210), (152, 232))) + pixel(340, 338, PROT)


@motiv(ORANGE)
def praesentation(b):
    b.hoch(strich('M256 330L196 428M256 330L316 428', '#ffffff', 22) + rund(76, 96, 360, 244, 26, 'url(#c)'))
    b.d(verlauf('ba', (0, '#ffb340'), (1, '#ff7a12')))
    b += ''.join(rund(x, 304 - h, 58, h, 10, 'url(#ba)') for x, h in ((132, 74), (226, 116), (320, 118))) + pixel(327, 128, PBLAU)


@motiv(TUERKIS)
def rechner(b):
    b.hoch(rund(120, 72, 272, 368, 44, 'url(#c)'))
    b += rund(150, 102, 212, 84, 20, '#2b4a4e')
    b += ''.join(rund(150 + s * 56, 212 + z * 54, 44, 40, 13, '#d5d5db') for z in range(4) for s in range(4) if not (z == 3 and s == 3))
    b += pixel(318, 372, PORANGE)


def _blatt(x0, y0, x1, y1, ecke=70):
    return (pfad('M%s %sH%sL%s %sV%sA24 24 0 0 1 %s %sH%sA24 24 0 0 1 %s %sV%sA24 24 0 0 1 %s %sZ' % (
        x0 + 24, y0, x1 - ecke, x1, y0 + ecke, y1 - 24, x1 - 24, y1, x0 + 24, x0, y1 - 24, y0 + 24, x0 + 24, y0), 'url(#c)')
        + pfad('M%s %sL%s %sH%sA20 20 0 0 1 %s %sZ' % (x1 - ecke, y0, x1, y0 + ecke, x1 - ecke + 20, x1 - ecke, y0 + ecke - 20), '#cfcfd6'))


@motiv(INDIGO)
def schreiben(b):
    b.hoch(_blatt(124, 76, 388, 436))
    b += pixel(164, 176, PBLAU) + rund(228, 178, 122, 16, 8, HELLGRAU) + rund(228, 206, 122, 16, 8, HELLGRAU) + zeilen(164, 256, (186, 186, 186, 110), 40)


@motiv(TANNE)
def tabellen(b):
    b.d('<clipPath id="bl"><rect x="88" y="108" width="336" height="296" rx="28"/></clipPath>')
    b.hoch(rund(88, 108, 336, 296, 28, 'url(#c)'))
    b += g(rund(88, 108, 336, 74, 0, '#bdeccd') + ''.join(rund(88, y, 336, 6, 0, '#cdd9d1') for y in (179, 253, 327)) + ''.join(rund(x, 108, 6, 296, 0, '#cdd9d1') for x in (197, 309)), clip_path='url(#bl)')
    b += pixel(234, 270, PORANGE)


@motiv(('#d7d7dd', '#a1a1aa'))
def text(b):
    b.hoch(rund(92, 84, 264, 344, 28, 'url(#c)'))
    b += zeilen(130, 140, (184, 184, 130), 46) + pixel(130, 282, PBLAU)
    b.d(verlauf('st', (0, '#ffb340'), (1, '#ff8412'), quer=True))
    b.hoch(g(rund(-24, -196, 48, 44, 12, '#f0596a') + rund(-24, -164, 48, 20, 0, '#d5d5db') + rund(-24, -146, 48, 206, 0, 'url(#st)')
             + pfad('M-24 60H24L6 106C3 113 -3 113 -6 106Z', '#f6d7b0') + pfad('M-11 93H11L6 106C3 113 -3 113 -6 106Z', TINTE), transform='translate(330 286) rotate(36) scale(.94)'))


@motiv(INDIGO)
def videos(b):
    b.d(verlauf('fi', (0, '#3a3a3d'), (1, '#0b0b0c')))
    loch = lambda y: ''.join(rund(76 + i * 62, y, 38, 30, 8, '#f4f4f6') for i in range(6) if not (y > 200 and i == 4))
    b.hoch(rund(28, 108, 456, 296, 0, 'url(#fi)'))
    b += loch(126) + loch(356) + rund(76, 176, 360, 160, 14, '#5a62ea')
    b += pfad('M222 204L312 248C319 252 319 260 312 264L222 308C214 312 208 308 208 300V212C208 204 214 200 222 204Z', '#ffffff') + pixel(322, 352, PGELB, 38)


@motiv(MINT)
def vorschau(b):
    b.d(verlauf('hi', (0, '#6db8f6'), (1, '#d3ecff')), '<clipPath id="bi"><rect x="104" y="136" width="304" height="240" rx="12"/></clipPath>')
    b.hoch(rund(76, 108, 360, 296, 30, 'url(#c)'))
    b += g(rund(104, 136, 304, 240, 0, 'url(#hi)') + pfad('M84 376L204 218L290 330L336 276L430 376Z', '#4a86ee') + pfad('M84 376C170 312 300 392 430 324V390H84Z', '#2f5fd0'), clip_path='url(#bi)')
    b += pixel(326, 166, PGELB)


@motiv(HIMMEL)
def wolke(b):
    b.hoch(pfad('M150 372C102 372 68 340 68 298C68 258 98 230 134 226C142 170 188 134 242 134C292 134 332 162 348 206C402 204 444 240 444 290C444 338 408 372 360 372Z', 'url(#c)'))
    b += pixel(234, 260, PBLAU)


@motiv(MINT)
def zeitmaschine(b):
    b.d(ROTVERLAUF)
    b += pfad('M150 158H362C398 178 404 206 404 236V380C404 416 384 436 348 436H164C128 436 108 416 108 380V236C108 206 114 178 150 158Z', '#ffffff', opacity='.42')
    b.hoch(apfel(256, 318, .68))
    b += strich('M150 162C116 182 112 208 112 236V380C112 414 130 432 164 432H348C382 432 400 414 400 380V236C400 208 396 182 362 162', '#ffffff', 13)
    b += strich('M144 240V350', '#ffffff', 15, opacity='.85')
    b.hoch(rund(136, 84, 240, 74, 20, 'url(#rot)') + rund(136, 128, 240, 12, 0, '#b71a2b', opacity='.45'))
    b += pixel(234, 306, '#ffffff')


@motiv(('#ffffff', '#ececef'))
def rettung(b):
    b.d(ROTVERLAUF, '<clipPath id="ri"><path clip-rule="evenodd" d="M256 88A168 168 0 1 0 256 424A168 168 0 1 0 256 88ZM256 184A72 72 0 1 1 256 328A72 72 0 1 1 256 184Z"/></clipPath>')
    seg = ''.join(g(pfad('M0 0L-66 -190H66Z', '#ffffff'), transform='translate(256 256) rotate(%d)' % w) for w in (45, 135, 225, 315))
    b.hoch(g(kreis(256, 256, 170, 'url(#rot)') + seg, clip_path='url(#ri)'))
    b += pixel(234, 234, PBLAU)


@motiv(KORALLE)
def erinnerungen(b):
    b.hoch(rund(108, 84, 296, 344, 34, 'url(#c)'))
    for i in range(3):
        y = 134 + i * 92
        if i:
            b += '<rect x="149" y="%d" width="46" height="46" rx="12" fill="none" stroke="#b9b9c1" stroke-width="9"/>' % y
        b += rund(226, y + 14, (134, 134, 96)[i], 18, 9, HELLGRAU)
    b += pixel(150, 135, PGRUEN)


@motiv(SCHIEFER)
def festplatten(b):
    b.d(verlauf('de', (0, '#ffffff'), (1, '#d9dbe2')))
    b.hoch(pfad('M132 142C136 126 146 118 162 118H350C366 118 376 126 380 142L426 290V350C426 378 410 394 382 394H130C102 394 86 378 86 350V290Z', 'url(#de)') + rund(86, 268, 340, 126, 36, 'url(#c)'))
    b += rund(130, 322, 148, 18, 9, '#b9bdc9') + pixel(340, 309, PGRUEN)


@motiv(GRAU)
def drucker(b):
    b.hoch(rund(156, 92, 200, 150, 14, '#ffffff'))
    b.hoch(rund(84, 190, 344, 176, 38, 'url(#c)'))
    b += rund(136, 292, 240, 22, 11, '#4a4a52') + pixel(350, 220, PGRUEN, 36)
    b.hoch(pfad('M156 303H356V410C356 419 351 424 342 424H170C161 424 156 419 156 410Z', '#ffffff'))
    b += zeilen(188, 340, (136, 90), 36)


@motiv()
def computer(b):
    b.d(verlauf('bi', (0, BLAU[0]), (1, BLAU[1])), verlauf('al', (0, '#fafafb'), (1, '#b9b9c1')))
    b.hoch(rund(84, 112, 344, 244, 28, TINTE) + pfad('M40 352H472V362C472 384 456 396 434 396H78C56 396 40 384 40 362Z', 'url(#al)'))
    b += rund(100, 128, 312, 208, 14, 'url(#bi)') + rund(212, 352, 88, 14, 7, '#a3a3ab') + pixel(234, 210, PGELB)


@motiv()
def zuletzt(b):
    b.d(verlauf('ra', (0, BLAU[0]), (1, BLAU[1])))
    b.hoch(kreis(256, 256, 196, 'url(#ra)'))
    b += kreis(256, 256, 158, 'url(#c)') + ''.join(strich('M256 116V132', '#b9b9c1', 12, transform='rotate(%d 256 256)' % w) for w in range(0, 360, 90))
    b += strich('M256 256V158', TINTE, 22) + strich('M256 256L330 300', TINTE, 22) + pixel(234, 234, PROT)


# ------------------------------------------------------------------ Ordner
def _ordner(b, zeichen=''):
    b.d(verlauf('hi', (0, '#5ba6f2'), (1, '#2b6fdf')), verlauf('vo', (0, '#94d2fb'), (1, '#4596f3')), verlauf('ka', (0, '#ffffff/.75'), (.2, '#ffffff/0')))
    b.defs[0] = schatten('s', 8, 10, .28)
    b.hoch(pfad('M48 144C48 116 62 102 90 102H182C198 102 208 106 218 118L236 138H422C450 138 464 152 464 180V390C464 412 450 424 428 424H84C62 424 48 412 48 390Z', 'url(#hi)')
           + pixel(374, 108, PGELB) + rund(76, 160, 360, 100, 14, '#ffffff'))
    b.hoch(pfad('M44 224C44 200 56 188 80 188H432C456 188 468 200 468 224V384C468 412 454 426 426 426H86C58 426 44 412 44 384Z', 'url(#vo)'))
    b += '<path d="M47 224C47 202 58 191 80 191H432C454 191 465 202 465 224" fill="none" stroke="#fff" stroke-width="6" opacity=".6"/>'
    if zeichen:
        b += g(zeichen, transform='translate(256 308)')


W = '#ffffff'
ORDNER = {
    'ordner': '',
    'ordner-downloads': strich('M0 -66V44M-48 2L0 50L48 2', W, 26),
    'ordner-dokumente': pfad('M-48 -72H16L50 -38V62C50 68 46 72 40 72H-40C-46 72 -50 68 -50 62V-62C-50 -68 -46 -72 -40 -72Z', W) + zeilen(-26, -18, (52, 52, 32), 28, '#5ea9f5', 11),
    'ordner-bilder': rund(-76, -60, 152, 120, 20, W) + pfad('M-60 44L-18 -12L14 28L32 8L62 44Z', '#4f9df3') + kreis(36, -26, 13, '#4f9df3'),
    'ordner-musik': strich('M-26 40V-50L46 -64V26', W, 17) + pfad('M-26 -60L46 -74V-44L-26 -30Z', W) + kreis(-42, 44, 24, W) + kreis(30, 30, 24, W),
    'ordner-netz': strich('M0 -34V4M-56 44V20C-56 10 -50 4 -40 4H40C50 4 56 10 56 20V44', W, 15) + rund(-28, -74, 56, 46, 12, W) + rund(-80, 32, 48, 40, 11, W) + rund(32, 32, 48, 40, 11, W),
    'ordner-oeffentlich': kreis(0, -34, 32, W) + pfad('M-62 66C-62 24 -34 10 0 10C34 10 62 24 62 66C62 70 59 73 55 73H-55C-59 73 -62 70 -62 66Z', W),
    'ordner-schreibtisch': rund(-80, -66, 160, 102, 18, W) + rund(-64, -50, 128, 70, 8, '#64adf6') + pfad('M-18 36H18L24 62H-24Z', W) + rund(-46, 56, 92, 16, 8, W),
    'ordner-start': pfad('M-8 -72C-3 -77 3 -77 8 -72L78 -8C84 -2 80 6 72 6H58V58C58 66 54 70 46 70H20V30C20 26 18 24 14 24H-14C-18 24 -20 26 -20 30V70H-46C-54 70 -58 66 -58 58V6H-72C-80 6 -84 -2 -78 -8Z', W),
    'ordner-videos': pfad('M-34 -62L58 -8C64 -4 64 4 58 8L-34 62C-42 66 -48 62 -48 54V-54C-48 -62 -42 -66 -34 -62Z', W),
    'ordner-vorlagen': '<rect x="-50" y="-68" width="100" height="136" rx="16" fill="none" stroke="#fff" stroke-width="14" stroke-linecap="round" stroke-dasharray="24 22"/>' + strich('M0 -26V26M-26 0H26', W, 16),
}
for _name, _z in ORDNER.items():
    def _f(b, z=_z):
        _ordner(b, z)
    _f.__name__ = _name.replace('-', '__')
    motiv()(_f)


@motiv(TUERKIS)
def streuobstwiese(b):
    # alter Rechner mit einem Apfelbaum auf dem Schirm
    b.hoch(rund(118, 74, 276, 330, 34, 'url(#c)') + rund(142, 398, 228, 40, 14, '#dfe3e6'))
    b += rund(150, 108, 212, 168, 20, TINTE)
    b += strich('M256 254V214', '#c98a55', 18) + kreis(256, 176, 46, '#8fdc7a') + kreis(222, 194, 28, '#8fdc7a') + kreis(290, 194, 28, '#8fdc7a')
    b += kreis(236, 168, 9, '#ff5b50') + kreis(280, 190, 9, '#ff5b50')
    b += rund(270, 330, 92, 14, 7, '#aab2b8') + pixel(150, 322, PGELB)


@motiv(INDIGO)
def fensterbrett(b):
    # Blumentopf und Klebezettel auf dem Brett
    b += rund(96, 84, 320, 260, 26, '#cfe0ff', opacity='.35') + strich('M256 84V344', '#ffffff', 10, opacity='.4')
    b.hoch(strich('M178 270V196', '#54c06a', 14) + kreis(178, 158, 34, '#ff8fb8') + kreis(178, 158, 13, '#ffe27a')
           + pfad('M126 262H230L216 344H140Z', '#f0703a'))
    b.hoch(g(rund(268, 206, 122, 122, 8, '#ffe978') + zeilen(286, 232, (84, 84, 52), 28, '#d9b93c', 10), transform='rotate(5 330 268)'))
    b.hoch(rund(66, 342, 380, 46, 16, 'url(#c)'))
    b += pixel(396, 262, PROT)
