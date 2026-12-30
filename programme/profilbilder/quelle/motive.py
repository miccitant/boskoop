"""Die Profilbilder als Zeichnungen: volle Flaeche 512 x 512, das Wichtige im Kreis (Radius 256).
Nur Flaechen und Verlaeufe, keine Filter und keine Schrift: so sind sie auch auf alten Macs sofort da."""
import math
import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(H, '..', '..')
sys.path[:0] = [os.path.join(P, 'pixel-symbole', 'quelle'), os.path.join(P, 'feinschliff-symbole', 'quelle')]
import heidi                                                        # noqa: E402
heidi.HAND = 0      # die Profilbilder behalten ihre geraden Kanten
from form import pfad, strich, kreis, rund, g, verlauf               # noqa: E402

TINTE = '#26222b'
BILDER = {}         # name -> svg, in der Reihenfolge der Auswahl


def bild(oben, unten):
    def deko(f):
        name = f.__name__.replace('_', '-')
        defs = [verlauf('h', (0, oben), (1, unten))]
        inhalt = f(defs.append)
        BILDER[name] = ('<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512"><defs>%s</defs>'
                        '<path d="M0 0H512V512H0Z" fill="url(#h)"/>%s</svg>' % (''.join(defs), inhalt))
        return f
    return deko


def ell(x, y, a, b, f, dreh=0, **k):
    t = ' transform="rotate(%s %s %s)"' % (dreh, x, y) if dreh else ''
    return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"%s%s/>' % (
        x, y, a, b, f, t, ''.join(' %s="%s"' % i for i in k.items()))


def paar(s):
    """dasselbe noch einmal gespiegelt"""
    return s + '<g transform="matrix(-1 0 0 1 512 0)">%s</g>' % s


def augen(dx, y, R=19, f=TINTE):
    return ''.join(kreis(256 + v * dx, y, R, f) + kreis(256 + v * dx + R * .32, y - R * .36, R * .34, '#fff') for v in (-1, 1))


def wangen(dx, y, f='#ff7d86', a=24, b=15, o='.45'):
    return paar(ell(256 - dx, y, a, b, f, opacity=o))


def mund(y, b=24, t=18, f=TINTE, w=9):
    """Schnauzen-Mund: zwei Boegen"""
    return strich('M%s %sQ%s %s 256 %sQ%s %s %s %s' % (256 - 2 * b, y, 256 - b, y + 2 * t, y, 256 + b, y + 2 * t, 256 + 2 * b, y), f, w)


def lachen(y, b=40, t=30, f=TINTE, w=10):
    return strich('M%s %sQ256 %s %s %s' % (256 - b, y, y + 2 * t, 256 + b, y), f, w)


def nase(y, b=24, h=20, f=TINTE):
    return pfad('M%s %sQ256 %s %s %sQ%s %s 256 %sQ%s %s %s %sZ' % (
        256 - b, y, y - 10, 256 + b, y, 256 + b, y + h * .7, y + h, 256 - b, y + h * .7, 256 - b, y), f)


# ---------------------------------------------------------------- Tiere
@bild('#ffd9a0', '#ff9f6b')
def katze(d):
    d(verlauf('a', (0, '#6e7391'), (1, '#4b4f6c')))
    s = ell(256, 520, 170, 130, '#4b4f6c')
    s += paar(pfad('M112 262L108 108Q110 84 132 98L238 172Z', '#5c607e') + pfad('M134 210L133 132L196 172Z', '#ffa9a8'))
    s += pfad('M256 146C364 146 424 206 424 290C424 376 350 424 256 424C162 424 88 376 88 290C88 206 148 146 256 146Z', 'url(#a)')
    s += pfad('M256 146C274 146 290 147 304 150L284 206Q256 226 228 206L208 150C222 147 238 146 256 146Z', '#3e415c')
    s += ell(256, 358, 84, 58, '#f6f3f4')
    for v in (-1, 1):
        s += ell(256 + v * 78, 278, 34, 36, '#ffe27a') + ell(256 + v * 78, 280, 15, 30, TINTE) + kreis(256 + v * 78 + 8, 264, 7, '#fff')
    return s + nase(322, 20, 20, '#ff8a8f') + mund(346, 20, 15) + paar(strich('M70 326L142 336M78 374L146 362', '#e9e6ee', 6))


@bild('#a5e3ff', '#58b4f2')
def hund(d):
    d(verlauf('a', (0, '#f8d29b'), (1, '#e9ab66')))
    s = ell(256, 524, 160, 130, '#e9ab66') + pfad('M140 432Q256 500 372 432L380 462Q256 536 132 462Z', '#ee4b55') + kreis(256, 496, 21, '#ffd54a')
    s += pfad('M256 112C350 112 398 176 398 272C398 372 340 438 256 438C172 438 114 372 114 272C114 176 162 112 256 112Z', 'url(#a)')
    s += pfad('M256 112C274 112 290 114 304 119C286 170 290 230 300 292H212C222 230 226 170 208 119C222 114 238 112 256 112Z', '#fff3df')
    s += ell(256, 344, 92, 76, '#fff3df')
    s += paar(pfad('M172 128C116 106 62 146 56 226C52 292 74 348 108 346C146 342 148 276 154 226C158 190 188 152 172 128Z', '#a9683a'))
    s += pfad('M226 372H286V410Q286 440 256 440Q226 440 226 410Z', '#ff7f8c') + strich('M256 376V412', '#e25d6d', 6)
    return s + augen(66, 258, 21) + nase(306, 34, 34) + strich('M256 336V360', TINTE, 9) + mund(360, 26, 18)


@bild('#8fe0c0', '#2fa98c')
def fuchs(d):
    d(verlauf('a', (0, '#ff9b4a'), (1, '#f26a24')))
    s = ell(256, 530, 160, 130, '#e8601d') + pfad('M176 432Q256 560 336 432Z', '#fff6ea')
    s += paar(pfad('M96 270L84 92Q86 64 112 80L236 172Z', '#f57a2e') + pfad('M118 206L112 120L184 168Z', '#53303a'))
    s += pfad('M256 148C340 148 400 184 436 268C440 280 436 288 426 294C376 330 318 440 256 440C194 440 136 330 86 294C76 288 72 280 76 268C112 184 172 148 256 148Z', 'url(#a)')
    s += paar(pfad('M80 288C130 278 196 288 226 340C238 362 248 400 256 440C194 440 136 330 86 294Z', '#fff6ea'))
    return s + augen(74, 270, 20) + nase(396, 28, 32)


@bild('#ffc3d6', '#ff8bb0')
def panda(d):
    s = ell(256, 536, 176, 130, '#2f2c38')
    s += paar(kreis(130, 148, 62, '#2f2c38') + kreis(130, 150, 30, '#4b4758'))
    d(verlauf('a', (0, '#ffffff'), (1, '#e9e6ee')))
    s += pfad('M256 104C366 104 422 180 422 274C422 372 352 430 256 430C160 430 90 372 90 274C90 180 146 104 256 104Z', 'url(#a)')
    s += paar(ell(174, 274, 46, 58, '#2f2c38', 28))
    for v in (-1, 1):
        s += kreis(256 + v * 74, 268, 20, '#fff') + kreis(256 + v * 72, 270, 14, TINTE) + kreis(256 + v * 72 + 5, 264, 5, '#fff')
    return s + nase(324, 26, 24) + mund(352, 24, 16) + wangen(120, 346)


@bild('#5a62b8', '#2a2c66')
def eule(d):
    d(verlauf('a', (0, '#b98357'), (1, '#8a5836')))
    s = ''.join(kreis(x, y, R, '#fff2b8') for x, y, R in ((78, 130, 6), (430, 104, 7), (468, 236, 5), (52, 258, 5), (352, 52, 5), (160, 48, 5)))
    s += pfad('M112 96C150 122 196 130 256 130C316 130 362 122 400 96C418 150 428 214 428 292C428 432 360 520 256 520C152 520 84 432 84 292C84 214 94 150 112 96Z', 'url(#a)')
    s += pfad('M256 300C330 300 366 372 362 520H150C146 372 182 300 256 300Z', '#f0d3a8')
    for y, n in ((392, 3), (438, 4), (484, 3)):
        for i in range(n):
            x = 256 + (i - (n - 1) / 2) * 50
            s += strich('M%s %sQ%s %s %s %s' % (x - 15, y, x, y + 24, x + 15, y), '#b98357', 9)
    s += paar(kreis(176, 236, 82, '#f8e3c0') + kreis(176, 236, 54, '#ffc53a') + kreis(180, 236, 34, TINTE) + pfad('M84 330C70 400 90 470 134 504C146 440 136 372 84 330Z', '#74472a'))
    s += kreis(192, 222, 12, '#fff') + kreis(344, 222, 12, '#fff')
    return s + pfad('M226 270Q256 252 286 270Q282 312 256 334Q230 312 226 270Z', '#ff8f2e')


@bild('#d8f3ff', '#8fcdf4')
def pinguin(d):
    d(verlauf('a', (0, '#3f4a72'), (1, '#252c4b')))
    s = pfad('M256 78C370 78 414 168 414 290C414 420 420 470 440 520H72C92 470 98 420 98 290C98 168 142 78 256 78Z', 'url(#a)')
    s += pfad('M256 214C282 166 372 162 372 262C372 306 354 326 354 372C354 430 372 480 384 520H128C140 480 158 430 158 372C158 326 140 306 140 262C140 162 230 166 256 214Z', '#ffffff')
    s += augen(62, 254, 20) + wangen(88, 306, '#ff9aa4')
    s += pfad('M204 292Q256 262 308 292Q296 338 256 342Q216 338 204 292Z', '#ff9a2e') + strich('M210 298Q256 312 302 298', '#d96f10', 7)
    return s + pfad('M126 404Q256 456 386 404L394 440Q256 498 118 440Z', '#ef4a57') + pfad('M318 446L372 432L388 520H330Z', '#d93646')


@bild('#d9c8ff', '#a98cf0')
def hase(d):
    d(verlauf('a', (0, '#ffffff'), (1, '#ece5f2')))
    s = ell(256, 536, 150, 130, '#ece5f2')
    s += pfad('M172 212C128 150 116 34 156 28C202 22 232 120 236 196Z', '#f7f3fa') + pfad('M180 186C152 136 142 62 162 58C186 56 206 126 212 178Z', '#ffb3c4')
    s += pfad('M276 196C282 126 300 62 350 60C412 60 436 120 420 166C410 190 386 178 372 160C358 142 346 156 340 212Z', '#f7f3fa')
    s += pfad('M302 178C308 128 322 86 352 84C376 84 392 102 400 124C376 112 346 120 330 186Z', '#ffb3c4')
    s += pfad('M256 172C346 172 400 228 400 308C400 390 338 436 256 436C174 436 112 390 112 308C112 228 166 172 256 172Z', 'url(#a)')
    s += rund(234, 372, 20, 30, 5, '#fff', stroke='#cfc4da', stroke_width=4) + rund(257, 372, 20, 30, 5, '#fff', stroke='#cfc4da', stroke_width=4)
    return s + augen(70, 290, 21) + nase(326, 19, 18, '#ff7f98') + mund(352, 22, 14) + wangen(104, 348)


@bild('#ffe08a', '#ffbd45')
def igel(d):
    d(verlauf('a', (0, '#7a5240'), (1, '#54362a')))
    n = 17
    z = []
    for i in range(2 * n + 1):
        w = math.pi * (1 + .22) * i / (2 * n) - math.pi * 1.11
        R = 222 if i % 2 else 176
        z.append('%.1f %.1f' % (256 + R * math.cos(w), 288 + R * math.sin(w)))
    s = pfad('M' + 'L'.join(z) + 'L420 520H92Z', 'url(#a)')
    s += ''.join(strich('M%s %sl%s -26' % (x, y, v), '#a87a5e', 9) for x, y, v in ((186, 146, -6), (236, 124, -2), (288, 126, 4), (336, 150, 8), (212, 176, -4), (262, 162, 0), (310, 178, 5)))
    s += paar(kreis(134, 252, 34, '#e9bd93') + kreis(134, 254, 17, '#c98d68'))
    s += pfad('M256 222C290 186 392 212 392 318C392 400 330 450 256 450C182 450 120 400 120 318C120 212 222 186 256 222Z', '#f9dcb8')
    return s + augen(64, 306, 20) + ell(256, 356, 31, 25, TINTE) + ell(248, 346, 9, 6, '#fff', opacity='.7') + lachen(392, 30, 15) + wangen(96, 362)


@bild('#9adcf7', '#4fa9e6')
def loewe(d):
    d(verlauf('a', (0, '#ffd071'), (1, '#f7ad3f')))
    s = ell(256, 540, 150, 120, '#f0a238')
    s += ''.join(kreis(256 + 142 * math.cos(math.radians(a)), 262 + 142 * math.sin(math.radians(a)), 62, '#c25a24') for a in range(0, 360, 30))
    s += ''.join(kreis(256 + 122 * math.cos(math.radians(a)), 262 + 122 * math.sin(math.radians(a)), 52, '#de7430') for a in range(15, 375, 30))
    s += paar(kreis(150, 166, 40, '#f7b74d') + kreis(152, 168, 20, '#c97a3a'))
    s += pfad('M256 136C338 136 382 194 382 270C382 350 330 400 256 400C182 400 130 350 130 270C130 194 174 136 256 136Z', 'url(#a)')
    s += paar(ell(222, 334, 40, 34, '#fff0d2')) + strich('M230 168Q256 186 282 168M238 196Q256 208 274 196', '#de8a35', 9)
    return s + augen(62, 252, 19) + nase(294, 28, 28, '#7a3322') + mund(330, 24, 17) + wangen(94, 308, '#ff7d5c')


@bild('#ffe9a8', '#ffcf5c')
def frosch(d):
    d(verlauf('a', (0, '#7fd66a'), (1, '#3fae52')))
    s = ell(256, 540, 190, 120, '#3fae52')
    s += paar(kreis(158, 164, 70, '#74d062') + kreis(158, 160, 48, '#fff') + kreis(166, 164, 30, TINTE))
    s += kreis(176, 152, 10, '#fff') + kreis(356, 152, 10, '#fff')
    s += pfad('M256 162C376 162 440 226 440 306C440 388 362 436 256 436C150 436 72 388 72 306C72 226 136 162 256 162Z', 'url(#a)')
    s += pfad('M256 436C190 436 134 418 102 386Q256 440 410 386C378 418 322 436 256 436Z', '#c9f0a4')
    return s + paar(ell(238, 262, 6, 9, '#2c7d3c')) + strich('M130 312Q256 408 382 312', '#1e5c33', 12) + wangen(148, 298, '#ff8f7a', 28, 18, '.6')


@bild('#b6efd8', '#62c7a4')
def koala(d):
    d(verlauf('a', (0, '#b3b9c9'), (1, '#8b92a8')))
    s = ell(256, 540, 160, 120, '#8b92a8') + ell(256, 540, 90, 90, '#eef0f5')
    s += paar(kreis(104, 200, 82, '#9aa1b5') + kreis(108, 204, 50, '#ffc9d2') + ''.join(kreis(x, y, 20, '#9aa1b5') for x, y in ((64, 240), (92, 256), (124, 258))))
    s += pfad('M256 118C354 118 402 186 402 276C402 372 338 430 256 430C174 430 110 372 110 276C110 186 158 118 256 118Z', 'url(#a)')
    return (s + augen(80, 262, 20) + pfad('M256 232C290 232 300 268 300 306C300 340 284 356 256 356C228 356 212 340 212 306C212 268 222 232 256 232Z', '#393646')
            + ell(243, 262, 10, 16, '#fff', opacity='.35') + lachen(378, 28, 14) + wangen(102, 328))


@bild('#c9d7ff', '#8aa4ee')
def waschbaer(d):
    d(verlauf('a', (0, '#a4a5b1'), (1, '#7c7d8c')))
    s = ell(256, 540, 165, 120, '#7c7d8c')
    s += paar(pfad('M108 246C86 178 86 118 108 98C140 84 196 122 222 160Z', '#6b6c7b') + pfad('M122 200C110 162 110 134 122 126C140 122 168 142 186 164Z', '#e8e6ea'))
    s += pfad('M256 138C344 138 404 188 430 280C414 380 340 434 256 434C172 434 98 380 82 280C108 188 168 138 256 138Z', 'url(#a)')
    s += paar(pfad('M96 292C104 232 172 204 238 246C250 280 236 318 196 336C156 350 116 336 96 292Z', '#fff') + pfad('M98 304C120 250 176 228 230 262C238 290 226 314 194 328C152 344 118 334 98 304Z', '#3a3644'))
    s += ell(256, 360, 74, 58, '#fff') + pfad('M238 138H274L268 300H244Z', '#3a3644')
    for v in (-1, 1):
        s += kreis(256 + v * 72, 286, 23, '#fff') + kreis(256 + v * 71, 287, 17, TINTE) + kreis(256 + v * 71 + 6, 280, 6, '#fff')
    return s + nase(324, 28, 26) + mund(356, 22, 15)


@bild('#4fd0d8', '#1b7fa8')
def oktopus(d):
    d(verlauf('a', (0, '#ff8fa6'), (1, '#ef5480')))
    s = ''.join(kreis(x, y, R, '#fff', opacity=o) for x, y, R, o in ((84, 150, 15, '.35'), (112, 100, 9, '.35'), (428, 128, 12, '.35'), (402, 82, 18, '.25'), (446, 210, 8, '.35')))
    s += paar(strich('M190 350C150 420 90 400 74 358C66 330 96 318 106 342', '#e24a76', 40) + strich('M208 370C190 450 140 480 92 470', '#ef5480', 42)
              + strich('M236 380C234 440 222 480 196 520', '#f7668c', 44))
    s += pfad('M256 88C356 88 404 160 398 246C394 306 366 336 362 392H150C146 336 118 306 114 246C108 160 156 88 256 88Z', 'url(#a)')
    s += ell(192, 142, 30, 17, '#fff', -32, opacity='.45')
    s += paar(kreis(196, 262, 36, '#fff')) + augen(57, 266, 23) + lachen(320, 26, 17)
    return s + wangen(104, 318, '#ffd0d8', 22, 14, '.8')


@bild('#bdefff', '#6cc6f4')
def wal(d):
    d(verlauf('a', (0, '#4f86e8'), (1, '#2c57b8')))
    s = '<g transform="translate(12 30) scale(.92)">' + strich('M214 150C214 96 172 74 146 96M214 150C214 90 256 66 284 92', '#fff', 20)
    s += pfad('M352 262C392 254 408 218 402 176C376 178 356 162 350 134C378 116 412 124 428 146C440 118 472 108 500 122C500 156 478 178 448 180C466 292 424 402 252 402C120 402 52 356 52 280C52 206 124 166 214 166C290 166 312 268 352 262Z', 'url(#a)')
    s += pfad('M54 296C130 330 260 336 372 354C340 386 300 402 252 402C130 402 58 362 54 296Z', '#dcecff')
    s += ''.join(strich('M%s %sQ%s %s %s %s' % (x, 336 + i * 5, x + 14, 364, x + 40, 384 - i * 2), '#a8c6ee', 7) for i, x in enumerate((122, 170, 218, 266)))
    s += kreis(138, 262, 17, TINTE) + kreis(144, 256, 6, '#fff') + ell(174, 292, 20, 12, '#ff9fb4', opacity='.6') + '</g>'
    s += pfad('M0 420Q64 392 128 420T256 420T384 420T512 420V512H0Z', '#2f8fd6') + pfad('M0 460Q64 434 128 460T256 460T384 460T512 460V512H0Z', '#2478bd')
    return s


@bild('#ffd2b0', '#ff9a86')
def dino(d):
    d(verlauf('a', (0, '#5fd0a4'), (1, '#2ea183')))
    s = ''.join(pfad('M%s %sL%s %sL%s %sZ' % t, '#ffc94a') for t in ((330, 116, 392, 86, 384, 158), (372, 168, 440, 158, 416, 226), (396, 240, 462, 246, 426, 304), (404, 318, 466, 340, 420, 386), (404, 398, 460, 432, 404, 462)))
    s += pfad('M236 92C336 84 402 152 408 262C412 350 418 430 440 520H176C190 470 200 430 196 396C136 398 72 378 66 318C62 272 96 258 118 238C122 160 160 98 236 92Z', 'url(#a)')
    s += pfad('M196 396C214 392 232 386 248 376C276 420 282 470 284 520H176C190 470 200 430 196 396Z', '#d6f5c6')
    s += ell(98, 284, 8, 11, '#1f7a62', 20) + strich('M92 338Q168 366 246 318', '#17614e', 11)
    s += pfad('M128 351L142 376L156 355Z', '#fff') + pfad('M176 354L190 376L204 344Z', '#fff')
    s += kreis(212, 200, 38, '#fff') + kreis(204, 204, 23, TINTE) + kreis(212, 194, 8, '#fff') + ell(256, 280, 24, 15, '#ff8f7a', opacity='.6')
    return s + ''.join(kreis(x, y, R, '#24906f', opacity='.6') for x, y, R in ((336, 200, 15), (362, 268, 20), (326, 334, 13), (366, 392, 17), (290, 132, 11)))


@bild('#c8f08e', '#7cc95a')
def biene(d):
    d(verlauf('a', (0, '#ffdf5a'), (1, '#ffb929')))
    d('<clipPath id="k"><path d="M256 156C360 156 412 226 412 306C412 396 344 446 256 446C168 446 100 396 100 306C100 226 152 156 256 156Z"/></clipPath>')
    s = paar(ell(98, 188, 92, 56, '#ffffff', 32, opacity='.85') + ell(100, 190, 58, 32, '#d8f0ff', 32))
    s += paar(strich('M214 172C206 126 186 104 158 96', TINTE, 12) + kreis(154, 94, 17, TINTE))
    s += '<g clip-path="url(#k)">' + rund(90, 150, 332, 300, 0, 'url(#a)') + rund(90, 356, 332, 40, 0, '#3a2f36') + rund(90, 424, 332, 40, 0, '#3a2f36') + '</g>'
    return s + augen(70, 262, 23) + lachen(296, 30, 18) + wangen(114, 306, '#ff7f5c', 24, 15, '.6')


# ---------------------------------------------------------------- Natur
@bild('#c9f2a0', '#79c85a')
def apfel(d):
    d(verlauf('a', (0, '#ff6f61'), (1, '#dd2a40')))
    s = ell(256, 442, 130, 18, '#3f8f3a', opacity='.35')
    s += pfad('M256 178C214 134 104 134 98 250C94 350 160 440 212 440C232 440 240 430 256 430C272 430 280 440 300 440C352 440 418 350 414 250C408 134 298 134 256 178Z', 'url(#a)')
    s += pfad('M150 212C166 184 190 178 206 182C184 192 166 212 160 250C158 270 134 256 150 212Z', '#fff', opacity='.5')
    return s + strich('M256 188C254 148 262 116 282 90', '#7a4426', 17) + pfad('M272 142C284 84 338 62 398 74C392 130 338 168 272 142Z', '#3fa34d') + strich('M290 134C318 122 346 104 372 88', '#8fdc7c', 6)


@bild('#7fd0ff', '#3f97ec')
def sonnenblume(d):
    s = ''
    for R, f, w0, L in ((170, '#ff9f1c', 11.25, 62), (150, '#ffcf33', 0, 62)):
        for i in range(16):
            s += '<g transform="rotate(%s 256 256)">%s</g>' % (i * 22.5 + w0, ell(256, 256 - R + 8, 30, L, f))
    s += kreis(256, 256, 106, '#6b3f23') + kreis(256, 256, 90, '#7f4d2b')
    for i in range(1, 90):
        w, R = i * 2.39996, 8.9 * math.sqrt(i)
        s += kreis(256 + R * math.cos(w), 256 + R * math.sin(w), 4.6, '#c98a4a' if i > 40 else '#4f2c17')
    return s


@bild('#ffb58a', '#ff7a7a')
def kaktus(d):
    d(verlauf('a', (0, '#6fcf7e'), (1, '#2f9d62')))
    d(verlauf('t', (0, '#fff0dc'), (1, '#f0cfa8')))
    s = kreis(256, 230, 176, '#fff', opacity='.18')
    s += strich('M150 214V244Q150 284 196 284H230', '#38a868', 48) + strich('M362 176V206Q362 250 316 250H280', '#38a868', 48)
    s += rund(202, 86, 108, 290, 54, 'url(#a)')
    s += ''.join(strich('M%s %sV%s' % t, '#d8f5c8', 7) for t in ((232, 130, 146), (232, 190, 206), (232, 250, 266), (256, 160, 176), (256, 220, 236), (256, 280, 296), (280, 130, 146), (280, 190, 206), (280, 310, 326)))
    s += ''.join('<g transform="rotate(%s 256 84)">%s</g>' % (a, ell(256, 62, 13, 23, '#ff4f86')) for a in range(-72, 73, 36)) + kreis(256, 84, 14, '#ffd84a')
    return s + pfad('M158 362H354L334 474Q332 486 320 486H192Q180 486 178 474Z', 'url(#t)') + rund(144, 340, 224, 46, 14, '#fff7ea') + augen(38, 420, 11) + lachen(434, 14, 8, w=7)


@bild('#7cc7a0', '#2c7a63')
def pilz(d):
    d(verlauf('a', (0, '#ff6258'), (1, '#d8283b')))
    d('<clipPath id="k"><path d="M256 92C366 92 442 176 442 258C442 292 412 304 380 304H132C100 304 70 292 70 258C70 176 146 92 256 92Z"/></clipPath>')
    s = pfad('M0 432Q128 392 256 426T512 414V512H0Z', '#225f4e')
    s += pfad('M196 290H316C312 344 326 390 344 436Q256 470 168 436C186 390 200 344 196 290Z', '#fff4df') + pfad('M196 290H316L314 322Q256 346 198 322Z', '#e3cba6')
    s += '<g clip-path="url(#k)">' + rund(60, 80, 400, 240, 0, 'url(#a)') + ell(232, 168, 46, 36, '#fff') + ell(352, 216, 36, 34, '#fff') + ell(124, 230, 34, 34, '#fff') + ell(246, 270, 24, 17, '#fff') + ell(330, 122, 20, 14, '#fff') + '</g>'
    return s + augen(28, 376, 11) + lachen(394, 14, 8, w=7) + strich('M96 452l-8 -36M112 454l6 -30M404 446l-6 -32M422 446l10 -28', '#7cc7a0', 9)


@bild('#ffd98a', '#ff7d6b')
def berge(d):
    d(verlauf('a', (0, '#6c5aa8'), (1, '#3c3478')))
    s = kreis(256, 196, 82, '#fff3c4') + kreis(256, 196, 120, '#fff3c4', opacity='.25')
    s += pfad('M-20 400L110 232L186 320L300 190L420 330L470 280L560 400V512H-20Z', '#c06a96')
    s += pfad('M-40 512L166 262L372 512Z', 'url(#a)') + pfad('M166 262L222 330L194 322L172 350L146 324L112 328Z', '#fff')
    s += pfad('M200 512L356 306L552 512Z', '#4d428c') + pfad('M356 306L408 361L380 356L354 382L332 356L316 359Z', '#fff')
    return s + pfad('M0 462Q130 424 256 456T512 446V512H0Z', '#2a2558')


@bild('#ffe9bd', '#ffc48a')
def welle(d):
    d(verlauf('a', (0, '#2aa7c9'), (1, '#12578f')))
    s = kreis(362, 142, 58, '#ff6b5a')
    s += pfad('M-10 360C40 200 150 96 272 112C360 124 404 186 392 244C372 206 326 194 292 212C240 240 250 318 330 344C400 364 470 340 522 316V522H-10Z', 'url(#a)')
    s += strich('M64 356C100 236 176 160 262 156M118 382C140 286 190 214 248 196M172 402C184 340 204 296 232 262', '#7fdcea', 11)
    s += pfad('M272 112C360 124 404 186 392 244C386 262 368 262 366 244C352 256 334 246 338 228C320 234 306 222 312 208C330 200 376 212 392 244C404 186 360 124 272 112C240 108 206 112 176 126C200 92 250 80 300 92C376 110 420 170 412 240', '#fff')
    s += ''.join(kreis(x, y, R, '#fff') for x, y, R in ((392, 252, 17), (362, 244, 15), (334, 230, 14), (312, 214, 11), (426, 284, 8), (404, 298, 6), (368, 284, 7)))
    return s + pfad('M-10 440Q64 400 140 436T290 436T440 432T540 436V522H-10Z', '#0f477c') + strich('M40 462Q80 444 120 462M210 474Q250 456 290 474M370 458Q410 440 450 458', '#5fc4dc', 8)


@bild('#3a3f8f', '#171a45')
def mond(d):
    d(verlauf('a', (0, '#fff6cf'), (1, '#ffd56b')))
    s = pfad('M300 92A170 170 0 1 0 420 330A142 142 0 1 1 300 92Z', 'url(#a)')
    for x, y, R in ((366, 176, 26), (434, 250, 13), (318, 250, 12), (96, 110, 13), (440, 128, 10), (70, 372, 10), (404, 420, 12)):
        q = R * .2
        s += pfad('M%s %sQ%s %s %s %sQ%s %s %s %sQ%s %s %s %sQ%s %s %s %sZ' % (x, y - R, x + q, y - q, x + R, y, x + q, y + q, x, y + R, x - q, y + q, x - R, y, x - q, y - q, x, y - R), '#fff3c4')
    s += strich('M150 280Q166 296 182 280', '#a9782a', 9) + strich('M214 338Q240 348 252 326', '#a9782a', 9) + ell(168, 322, 20, 13, '#ff9f6b', opacity='.6')
    return s + pfad('M300 470C270 470 262 432 292 424C296 392 344 386 358 412C388 398 418 424 404 450C402 464 392 470 380 470Z', '#5b62b8', opacity='.8')


@bild('#bfe9ff', '#8fd3f5')
def obstbaum(d):
    d(verlauf('a', (0, '#63c55c'), (1, '#2f8f4a')))
    s = kreis(410, 118, 40, '#ffd84a') + ell(110, 122, 50, 18, '#fff') + ell(138, 106, 32, 20, '#fff')
    s += pfad('M0 424Q256 344 512 424V512H0Z', '#8ed65f') + pfad('M0 470Q180 420 512 474V512H0Z', '#6cc04a')
    s += pfad('M230 300H282C280 356 288 396 306 428Q256 444 206 428C224 396 232 356 230 300Z', '#8a5636')
    s += ''.join(kreis(x, y, R, 'url(#a)') for x, y, R in ((176, 236, 74), (336, 236, 74), (212, 160, 72), (302, 160, 72), (256, 248, 86)))
    s += ''.join(kreis(x, y, 18, '#ee3f4c') + kreis(x - 5, y - 6, 5, '#ffb0a8') for x, y in ((166, 228), (222, 156), (302, 172), (252, 242), (344, 242), (200, 290), (310, 296)))
    return s + kreis(372, 424, 17, '#ee3f4c') + kreis(146, 436, 17, '#ee3f4c')


# ---------------------------------------------------------------- Dinge
@bild('#4b4fa8', '#1c1d52')
def rakete(d):
    d(verlauf('a', (0, '#ffffff'), (1, '#d9deec'), quer=True))
    s = ''.join(kreis(x, y, R, '#fff', opacity='.8') for x, y, R in ((210, 72, 5), (56, 240, 5), (420, 330, 6), (388, 412, 5), (60, 290, 5), (200, 440, 5), (446, 208, 4)))
    s += kreis(120, 168, 34, '#ffb36b') + ell(120, 168, 60, 11, '#ffe0a8', -20)
    r = pfad('M214 368Q256 520 298 368Z', '#ff8b2e') + pfad('M232 368Q256 460 280 368Z', '#ffe066')
    r += paar(pfad('M196 262C150 288 136 332 142 384L206 346Z', '#ee4455'))
    r += pfad('M256 48C318 98 334 190 320 288L304 370H208L192 288C178 190 194 98 256 48Z', 'url(#a)')
    r += pfad('M256 48C284 70 302 102 312 142H200C210 102 228 70 256 48Z', '#ee4455')
    r += kreis(256, 206, 42, '#3b4a8c') + kreis(256, 206, 30, '#7fd3ff') + pfad('M234 204A24 24 0 0 1 258 182', 'none', stroke='#fff', stroke_width=7, stroke_linecap='round') + rund(196, 322, 120, 20, 0, '#ee4455')
    return s + '<g transform="rotate(38 256 256) translate(0 12)">%s</g>' % r


@bild('#c7a5ff', '#7a4be0')
def schallplatte(d):
    s = kreis(256, 256, 196, '#1b1a20')
    s += ''.join('<circle cx="256" cy="256" r="%s" fill="none" stroke="#3a3842" stroke-width="4"/>' % R for R in (176, 158, 140, 122, 104))
    s += pfad('M256 256L130 106A196 196 0 0 1 214 64.600Z', '#fff', opacity='.16') + pfad('M256 256L382 406A196 196 0 0 1 298 447.400Z', '#fff', opacity='.16')
    return s + kreis(256, 256, 78, '#ff5f8f') + pfad('M178 256A78 78 0 0 1 334 256Z', '#ffc93c') + kreis(256, 256, 13, '#f3ecff')


@bild('#ffc766', '#ff8f3c')
def gitarre(d):
    d(verlauf('a', (0, '#e4573d'), (1, '#a92a35')))
    r = rund(236, 6, 40, 250, 6, '#5b3526') + ''.join(rund(236, y, 40, 5, 0, '#e2c08c') for y in range(34, 200, 26))
    r += pfad('M256 186C318 186 344 214 334 256C328 282 334 292 352 314C396 370 356 456 256 456C156 456 116 370 160 314C178 292 184 282 178 256C168 214 194 186 256 186Z', 'url(#a)', stroke='#fff2dc', stroke_width=9)
    r += kreis(256, 292, 42, '#fff2dc') + kreis(256, 292, 33, '#33191c') + rund(204, 384, 104, 19, 8, '#33191c')
    r += ''.join(strich('M%s 0V390' % x, '#fff2dc', 3) for x in (243, 252, 261, 270))
    return kreis(256, 256, 190, '#fff', opacity='.16') + '<g transform="rotate(35 256 256) translate(0 -22) ">%s</g>' % r


@bild('#a9eadf', '#4cc0b4')
def fahrrad(d):
    s = pfad('M0 372H512V512H0Z', '#2f9f98') + strich('M40 430H130M200 446H300M380 428H470', '#8fe0d4', 9)
    for x in (142, 370):
        s += '<circle cx="%s" cy="314" r="78" fill="none" stroke="#26313f" stroke-width="15"/>' % x
        s += ''.join(strich('M%s 314L%.1f %.1f' % (x, x + 70 * math.cos(a * math.pi / 6), 314 + 70 * math.sin(a * math.pi / 6)), '#e9fffb', 3) for a in range(12)) + kreis(x, 314, 10, '#26313f')
    s += strich('M142 314L206 200H336L244 314ZM206 200L244 314M370 314L326 158', '#ff5a4f', 17)
    s += strich('M326 158L306 146M326 158H372Q388 160 384 180', '#26313f', 15) + strich('M206 200L196 172', '#26313f', 13) + rund(156, 154, 80, 21, 10, '#26313f')
    return s + kreis(244, 314, 21, '#ffd24a') + strich('M244 314L262 352M250 354H276', '#26313f', 10)


@bild('#ffe2c4', '#f5b78a')
def kaffee(d):
    d(verlauf('a', (0, '#ffffff'), (1, '#dfe6f2')))
    s = ell(256, 436, 176, 28, '#c97f58', opacity='.45') + ell(256, 420, 170, 28, '#fff') + ell(256, 414, 118, 15, '#d8dfec')
    s += '<path d="M374 262H404C460 262 460 352 390 352H362" fill="none" stroke="#e6ecf6" stroke-width="28"/>'
    s += pfad('M116 226H396C396 340 366 414 296 414H216C146 414 116 340 116 226Z', 'url(#a)') + ell(256, 226, 140, 34, '#f4f7fc') + ell(256, 229, 121, 25, '#7a4326')
    s += pfad('M256 247C226 236 212 226 222 218C234 210 250 214 256 222C262 214 278 210 290 218C300 226 286 236 256 247Z', '#f2d3aa')
    s += pfad('M256 378C196 338 204 296 232 296C246 296 254 306 256 314C258 306 266 296 280 296C308 296 316 338 256 378Z', '#ee4b55')
    return s + strich('M206 170C186 146 224 128 206 98M256 160C236 132 276 112 256 78M306 170C286 146 324 128 306 98', '#fff', 14, opacity='.85')


@bild('#8fd8ff', '#d8f3ff')
def heissluftballon(d):
    d('<clipPath id="k"><path d="M256 50C356 50 410 122 410 200C410 280 334 330 306 372H206C178 330 102 280 102 200C102 122 156 50 256 50Z"/></clipPath>')
    s = ell(84, 380, 78, 27, '#fff') + ell(120, 358, 46, 28, '#fff') + ell(440, 300, 66, 23, '#fff') + ell(414, 282, 38, 24, '#fff')
    s += '<g clip-path="url(#k)">' + rund(90, 40, 332, 340, 0, '#ff5d5d')
    s += ell(256, 206, 118, 200, '#ffc93c') + ell(256, 206, 76, 200, '#ff8b3d') + ell(256, 206, 32, 200, '#fff3d6')
    s += pfad('M90 184Q256 240 422 184V218Q256 274 90 218Z', '#3f6fe0') + '</g>'
    s += strich('M212 372L222 418M300 372L290 418M256 372V418', '#7a4a2c', 6)
    return s + rund(212, 414, 88, 58, 13, '#b8733f') + rund(206, 408, 100, 17, 8, '#8a4f2a') + strich('M228 440H284M228 456H284', '#d99a62', 5)


@bild('#ffb59c', '#ffe2b0')
def segelboot(d):
    d(verlauf('a', (0, '#2f9fd0'), (1, '#1a5f9e')))
    s = kreis(150, 170, 54, '#fff4cf') + strich('M366 122Q382 104 396 122Q410 104 426 122M416 172Q426 160 436 172Q446 160 456 172', '#8a4f5c', 7)
    s += rund(254, 72, 11, 290, 4, '#6b3f2a') + pfad('M244 92C246 190 210 270 134 330H244Z', '#fff') + pfad('M276 120C330 170 366 246 376 330H276Z', '#f0505a') + pfad('M265 72L314 88L265 104Z', '#ffc93c')
    s += pfad('M104 350H408C396 398 366 428 340 432H172C146 428 116 398 104 350Z', '#7a452c') + pfad('M104 350H408L402 370H110Z', '#fff2dc')
    return s + pfad('M0 414Q43 388 86 414T170 414T256 414T342 414T426 414T512 414V512H0Z', 'url(#a)') + strich('M70 460Q100 446 130 460M220 470Q250 456 280 470M360 456Q390 442 420 456', '#7fd0ea', 8)


@bild('#7a6cf0', '#3a2fa8')
def astronaut(d):
    d(verlauf('a', (0, '#ffffff'), (1, '#d5dbea')))
    d(verlauf('v', (0, '#2b3570'), (1, '#121738')))
    s = ''.join(kreis(x, y, R, '#fff', opacity='.85') for x, y, R in ((70, 170, 6), (112, 92, 5), (430, 96, 6), (462, 210, 5), (330, 46, 5), (44, 290, 4)))
    s += pfad('M92 520C92 430 160 396 256 396C352 396 420 430 420 520Z', '#e3e8f3') + rund(206, 440, 100, 80, 12, '#fff') + kreis(230, 468, 9, '#ee4b55') + kreis(258, 468, 9, '#ffc93c') + kreis(286, 468, 9, '#4cc97a')
    s += paar(rund(64, 210, 48, 92, 20, '#ff8b3d')) + kreis(256, 252, 166, 'url(#a)')
    s += rund(134, 160, 244, 190, 92, '#b9c2d8') + rund(144, 170, 224, 170, 84, 'url(#v)')
    s += pfad('M176 238C178 210 196 190 226 188C236 188 238 200 228 204C208 210 198 222 194 242C192 254 176 252 176 238Z', '#fff', opacity='.8')
    s += pfad('M200 320C232 292 300 288 346 304C324 332 296 340 284 340H228C218 338 208 332 200 320Z', '#5fc4f0', opacity='.55')
    return s + kreis(320, 224, 7, '#fff') + kreis(290, 252, 4, '#fff') + kreis(336, 262, 4, '#fff')


# ---------------------------------------------------------------- Pixel (Formensprache von Heidi Trimmels Apfel)
def pixel_bild(name, oben, unten, zeichen, farben, modul=30):
    zeilen = zeichen.split()
    b, h = max(map(len, zeilen)), len(zeilen)
    k = modul / (heidi.M * 4)
    ox, oy = heidi.mitte(zeilen, ''.join(farben))
    fig = heidi.figur(name, zeilen, farben, ox, oy)
    assert b * modul < 400 and h * modul < 400, name
    BILDER[name] = ('<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512"><defs>%s</defs>'
                    '<path d="M0 0H512V512H0Z" fill="url(#h)"/><g transform="translate(256 256) scale(%.4f) translate(-256 -256)">%s</g></svg>'
                    % (verlauf('h', (0, oben), (1, unten)), k, fig))


def pixel_apfel(name, oben, unten, farbe):
    k = 6.0             # Heidis Apfel im Original, 49 x 54 Einheiten
    fig = heidi.apfel((512 - 49 * k) / 8, (512 - 54 * k) / 8, farbe, k / 4)
    BILDER[name] = ('<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512"><defs>%s</defs>'
                    '<path d="M0 0H512V512H0Z" fill="url(#h)"/>%s</svg>' % (verlauf('h', (0, oben), (1, unten)), fig))


pixel_apfel('pixel-apfel-rot', '#e0533f', '#a8352a', '#fff4dc')
pixel_apfel('pixel-apfel-blau', '#5aa6f0', '#2357b6', '#fff4dc')
pixel_bild('pixel-herz', '#ffd0dc', '#ff9dba', '''
.###..###.
####.#####
#oo#######
#o########
##########
.########.
..#######.
...#####..
....##....''', {'#': '#e0325a', 'o': '#ffd9e2'})
pixel_bild('pixel-geist', '#6a5bd0', '#33287f', '''
...####...
.########.
.#########
##oo##oo##
##oo##oo##
##########
###oooo###
##########
##########
##.###.##.
#...#...#.''', {'#': '#fff4dc', 'o': '#33287f'})
pixel_bild('pixel-katze', '#ffd98a', '#f5a94a', '''
.#.......#.
.##.....##.
.#########.
###########
##oo###oo##
##oo###oo##
###########
####ooo####
#####o#####
.#########.
..#######..''', {'#': '#3b2a3a', 'o': '#ffd98a'})
pixel_bild('pixel-roboter', '#8fe6d6', '#2f9a9a', '''
.....#.....
.....#.....
..#######..
.#########.
.##oo#oo##.
###oo#oo###
###########
.#########.
.##ooooo##.
.#########.
...##.##...''', {'#': '#1d3b4a', 'o': '#ffd84a'})
pixel_bild('pixel-monster', '#2b2e55', '#14162e', '''
.#.......#.
.##.....##.
..#######..
.#########.
###ooooo###
###oxxoo###
###oxxoo###
.##ooooo##.
.#########.
..###.###..
..##...##..''', {'#': '#6fe07a', 'o': '#ffffff', 'x': '#14162e'})
pixel_bild('pixel-schwert', '#a7d8ff', '#5a9fe8', '''
.........##
........###
.......###.
......###..
.....###...
o...###....
oo.###.....
.ooo#......
..ooo......
.oo.oo.....
oo...o.....''', {'#': '#ffffff', 'o': '#5b3526'})
