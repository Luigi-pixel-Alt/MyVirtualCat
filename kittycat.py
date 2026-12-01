"""
Gato passeador de desktop v12 (Windows) - o gato gordo e dorminhoco: laser, corrida louca, curioso e derruba coisas.

- Anda ate um lugar da TELA PRINCIPAL (janela aberta, icone visivel da area
  de trabalho ou o "chao", que e o topo da barra de tarefas), senta e dorme la.
- Quando uma janela abre ou fecha, ele "atualiza" e vai pra outro lugar.
- Botao direito nele: menu pra dar coisas (peixe, leite, novelo, ratinho) ou fechar.
- Clique esquerdo: acorda e escolhe outro lugar.
- SEGURE e ARRASTE o gato pra pega-lo no colo. Ao soltar, ele cai no lugar mais proximo
  embaixo dos pezinhos (janela, icone ou o chao).
- Fica bastante tempo em cada lugar (SONO_JANELA / SONO_ICONE) e, quando uma janela
  abre ou fecha, so sai depois de MIN_ESTADIA segundos.
- EXCECOES: lista de programas, janelas ou icones onde ele NUNCA fica.
- Dormindo ele faz gracinhas de vez em quando (se lambe, se estica, olha em volta)
  e solta frases em um balaozinho. De noite (22h as 6h) ele dorme muito mais.
- Cor (COR_GATO) e gordura (GORDURA) ajustaveis la embaixo.
- Botao DIREITO no gato: abre o anel de bolinhas azuis girando em volta da cabeca dele.
  Clique numa bolinha pra dar o item (a ultima fecha o gato). Botao direito de novo fecha.
  (Shift + botao direito abre o menu de texto antigo.)
- PASTAS: o gato pode entrar numa pasta da area de trabalho (lista PASTAS) e ficar la
  dentro ate voce abrir aquela pasta; ai ele aparece em cima da janela. Se voce soltar
  o gato em cima do icone de uma dessas pastas, ele tambem entra.
- ALARME: de madrugada (ALARME_DORMIR) ele anda ate o relogio e manda voce dormir.
- SONS: toca mp3 da pasta "sons" (ao lado deste arquivo) em certos momentos (veja SONS).
- CARINHO: passe o mouse por cima do gato, de um lado pro outro, SEM clicar. Ele fecha os
  olhinhos, ronrona (tremidinha) e sobem coracoezinhos. Parou de mexer, o carinho acaba.

- PONTINHO VERMELHO: no anel, a bolinha vermelha liga um pontinho que segue o mouse por
  alguns segundos (LASER_SEGUNDOS) e o gato corre atras dele.
- CORRIDA LOUCA (zoomies): de vez em quando (e mais de noite) ele sai disparado pela barra
  de tarefas de um lado pro outro e depois senta ofegante.
- CURIOSO: quando uma janela nova abre, ele costuma ir espiar ela.
- DERRUBAR: as vezes, em vez de comer o item, ele empurra da borda da janela e o item cai.

Instalar antes:  pip install pywin32 pillow
Coloque a spritesheet do gato na MESMA PASTA deste arquivo, com o nome gato.png
"""
import ctypes
import math
import os
import random
import re
import sys
import time
import traceback
import tkinter as tk
from ctypes import wintypes

import win32gui
import win32process
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFont, ImageOps, ImageTk

# faz as coordenadas baterem com a tela em monitores com escala (125%, 150%...)
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

# ---------------- configuracoes ----------------
SPRITESHEET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gato.png")
VELOCIDADE = 3               # pixels por passo, na escala 2 (cresce junto com o gato)
SONO_JANELA = (3600, 5400)   # (minimo, maximo) em segundos dormindo em cima de janela ou do chao
SONO_ICONE = (3600, 7200)    # (minimo, maximo) em segundos dormindo em cima de um icone
MIN_ESTADIA = 20             # segundos minimos parado antes de sair por causa de janela nova
# Lugares onde o gato nunca fica (e que nao fazem ele mudar de lugar quando abrem/fecham).
# Escreva parte do nome do programa (ex.: "discord.exe"), do titulo da janela ou do nome
# do icone da area de trabalho, sem se preocupar com maiusculas. Exemplo:
#   EXCECOES = ["discord", "spotify", "halo"]
EXCECOES = []
MOSTRAR_LOG = True           # True: o CMD mostra o que o gato esta fazendo (bom pra estudar)
                             # False: tenta esconder o CMD (veja a dica sobre .pyw no fim do arquivo)
VEL_SEGUIR = 3               # velocidade maxima com que ele acompanha uma janela que mexe
                             # (multiplo da velocidade de andar; menor = mais calmo)
VIDAS = 7                    # por enquanto so aparece numa fala do gato quando ele pousa
GRAVIDADE = 0.6              # quanto a queda acelera quando voce solta o gato (pixels por passo)
QUEDA_MAX = 18               # velocidade maxima da queda (pixels por passo)
GORDURA = 1.3                # 1.0 = gato normal; maior = gato mais gordinho (alarga o sprite)
COR_GATO = "cinza"         # "cinza" (original), "laranja", "preto" ou "branco"
NOITE = (22, 6)              # das 22h as 6h (relogio do PC) ele dorme bem mais...
FATOR_NOITE = 3              # ...quantas vezes mais tempo
EXTRAS = (15, 40)            # de quantos em quantos segundos ele faz uma gracinha dormindo
FALAS_LIGADAS = True         # False = o gato nunca fala
FALA_ALEATORIA = (60, 180)   # segundos entre falas espontaneas (None = so fala quando algo acontece)
FALAS_SONO = ["zzz...", "zzz... Meaw...", "mais cinco minutinhos...","mais cinco minutinhos.. Meoww...", "meow...", "...",
              "Long live Tomato..."]
FALAS_PEGAR = ["ei!", "Me solta!","Me solta!! Meow!", "meoW!?", "que isso?!","Me deixa em paz...! meow..!"]
FALAS_POUSO = ["meow.", "...", "ok.", f"quase perdi uma das minhas {VIDAS} vidas"]
FALAS_COMER = ["nhamM!", "obrigado!", "hmm.","Delica de comida"]
FALAS_CARINHO = ["prrr...", "prrrr ♥", "mais um pouquinho...", "ronrom", "ai, que bom", "meow... prrr"]
CARINHO_DIST = 120           # quantos pixels de "vai e vem" do mouse contam como carinho
ZOOMIES_CHANCE = 0.12        # chance de sair numa corrida louca ao escolher um lugar (dobra de noite)
FALAS_ZOOM = ["*correndo super rapido*", "MEOWWW!!", "MIAWWWW!!"]
FALAS_ZOOM_FIM = ["Parei...", "cansei.", "..."]
CURIOSO_CHANCE = 0.7         # chance de ir espiar uma janela que acabou de abrir
FALAS_CURIOSO = ["o que e isso?", "hmm?", "o que tem ai?"]
DERRUBAR_CHANCE = 0.4        # chance de empurrar o item da borda da janela em vez de comer
FALAS_DERRUBAR = ["ehhh...", "oops.", "nao fui eu.", "a gravidade que fez isso"]
LASER_SEGUNDOS = 25          # quanto tempo o pontinho vermelho segue o mouse
FALAS_LASER = ["VOCÊ!!!", "eu vou pegar!", "MEOW!!"]
FALAS_LASER_FIM = ["cade ele?", "sumiu...", "eu quase peguei."]
ALARME_DORMIR = (21, 5)      # faixa de horas em que o gato te manda dormir (None = desligado)
                             # (pra testar agora: (0, 24) e ALARME_INTERVALO = 1)
ALARME_INTERVALO = 30        # de quantos em quantos minutos ele repete o aviso
FALAS_ALARME = ["OLHA AS HORAS FI, VAI DORMI! ({hora})", "{hora} e voce ainda acordado?!",
                "VAI DORMI, SAO {hora}!","Se você não desligar esse computador eu desligo, são {hora}!"]  # {hora} vira a hora atual (ex.: 23:40)
PASTAS = ["xbox 720","Lixeira"]        # pastas da area de trabalho onde ele pode entrar (nome do icone).
                             # Ex.: PASTAS = ["zelda", "Aurora"]
PASTA_CHANCE = 0.25          # chance de ele ir entrar numa pasta quando escolhe um lugar novo
PASTA_MAX_MIN = 10           # se voce nao abrir a pasta, ele sai sozinho depois de tantos minutos
SONS_LIGADOS = True          # False = gato mudo
VOLUME = 60                  # de 0 a 100
# Sons: evento -> lista de arquivos (dentro da pasta "sons", ao lado deste arquivo).
# Ele sorteia um da lista. Lista vazia = sem som nesse evento.
SONS = {
    "pegar":   ["Pink-mew-gasp.mp3"],               # "ME SOLTA!"
    "soltar":  ["meow_jEHtSyd.mp3","minecraft-cat-meow.mp3"],
    "carinho": ["cat-hello.mp3", "minecraft-cat-meow.mp3","secondary-meow.mp3"],
    "comer":   ["secondary-meow.mp3","minecraft-cat-meow.mp3"],
    "alarme":  ["cat-ringtone-iphone.mp3"],                     # o gato te ligando pra dormir
    "clique":  ["secondary-meow.mp3", "minecraft-cat-meow.mp3"],
    "menu":    ["cat-hello.mp3"],
    "fala":    ["meow_jEHtSyd.mp3", "secondary-meow.mp3", "minecraft-cat-meow.mp3"],
    "derrubar": ["minecraft-cat-meow.mp3"],
    "laser":   ["discord-cat-scream.mp3"],                      # "PONTINHO!!!"
}
SOM_ESPERA = {"carinho": 8}  # segundos minimos entre dois sons do MESMO evento (nao listado = sem espera)
ANEL_R = 70                  # raio do anel de bolinhas (pixels)
ANEL_D = 44                  # tamanho de cada bolinha
ANEL_DH = 52                 # tamanho da bolinha com o mouse em cima
ANEL_VEL = 18                # graus por segundo que o anel gira
ANEL_AUTO_FECHAR = 8         # segundos sem mexer o mouse ate o anel fechar sozinho
TEMPO_COMENDO = 3            # segundos lambendo o bigode depois de ganhar um item
ESCALA_MIN, ESCALA_MAX = 2, 2  # tamanho do gato (2 = 64 px, 3 = 96 px, 4 = 128 px)
IGNORAR = {"Progman", "WorkerW", "Shell_TrayWnd", "TkTopLevel"}
CHAVE = "#ff00ff"            # cor que vira transparente (magenta)
CHAVE_RGB = (255, 0, 255)

# o que da pra dar pro gato (nome no menu -> emoji do item)
ITENS = {
    "🐟 peixe": "🐟",
    "🥛 leite": "🥛",
    "🧶 novelo": "🧶",
    "🐭 ratinho": "🐭",
}

# tela principal (a que fica na posicao 0,0)
TELA_W = ctypes.windll.user32.GetSystemMetrics(0)
TELA_H = ctypes.windll.user32.GetSystemMetrics(1)

# ---------------- log (o que aparece no CMD) ----------------
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def log(msg):
    if MOSTRAR_LOG:
        print(time.strftime("[%H:%M:%S]"), msg, flush=True)


if not MOSTRAR_LOG:
    try:
        _console = ctypes.windll.kernel32.GetConsoleWindow()
        if _console:
            ctypes.windll.user32.ShowWindow(_console, 0)  # 0 = esconder
    except Exception:
        pass

# ---------------- sons ----------------
# Toca mp3 pelo proprio Windows (MCI), sem instalar nada.
PASTA_SONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sons")
winmm = ctypes.windll.winmm
_som = {"ultimo": 0.0, "avisou": set(), "por_evento": {}}


def _mci(comando):
    """Manda um comando pro MCI; se der erro, devolve o texto do erro (senao, None)."""
    erro = winmm.mciSendStringW(comando, None, 0, 0)
    if erro:
        msg = ctypes.create_unicode_buffer(256)
        winmm.mciGetErrorStringW(erro, msg, 256)
        return msg.value
    return None


def tocar_som(evento):
    if not SONS_LIGADOS:
        return
    arquivos = SONS.get(evento) or []
    agora = time.time()
    if not arquivos or agora - _som["ultimo"] < 0.4:
        return
    if agora - _som["por_evento"].get(evento, 0) < SOM_ESPERA.get(evento, 0):
        return  # esse evento tocou ha pouco: nao repete
    caminho = os.path.join(PASTA_SONS, random.choice(arquivos))
    if not os.path.exists(caminho):
        if caminho not in _som["avisou"]:
            _som["avisou"].add(caminho)
            log(f"som nao encontrado: {caminho}")
        return
    _som["ultimo"] = agora
    _som["por_evento"][evento] = agora
    try:
        _mci("close gato")  # um canal so: o som novo corta o anterior, nao empilha
        erro = _mci(f'open "{caminho}" type mpegvideo alias gato')
        if erro:
            log(f"erro ao abrir {os.path.basename(caminho)}: {erro}")
            return
        _mci(f"setaudio gato volume to {int(VOLUME) * 10}")
        _mci("play gato")
    except Exception as e:
        log(f"erro no som: {e}")


# ---------------- icones da area de trabalho ----------------
# O Windows guarda os icones numa lista (SysListView32) dentro do Explorer.
# Pra ler a posicao de cada um, pedimos ao Explorer e lemos a memoria dele.
LVM_GETITEMCOUNT = 0x1004
LVM_GETITEMRECT = 0x100E
LVIR_ICON = 1
PROCESS_VM_OPERATION, PROCESS_VM_READ, PROCESS_VM_WRITE = 0x8, 0x10, 0x20
MEM_COMMIT, MEM_RESERVE, MEM_RELEASE, PAGE_READWRITE = 0x1000, 0x2000, 0x8000, 0x04

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = wintypes.HANDLE
k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
k32.VirtualAllocEx.restype = wintypes.LPVOID
k32.VirtualAllocEx.argtypes = [wintypes.HANDLE, wintypes.LPVOID, ctypes.c_size_t,
                               wintypes.DWORD, wintypes.DWORD]
k32.VirtualFreeEx.argtypes = [wintypes.HANDLE, wintypes.LPVOID, ctypes.c_size_t, wintypes.DWORD]
k32.WriteProcessMemory.argtypes = [wintypes.HANDLE, wintypes.LPVOID, wintypes.LPCVOID,
                                   ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, wintypes.LPCVOID, wintypes.LPVOID,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.CloseHandle.argtypes = [wintypes.HANDLE]
k32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                           ctypes.POINTER(wintypes.DWORD)]
LVM_GETITEMTEXTW = 0x1073


class LVITEM(ctypes.Structure):
    _fields_ = [("mask", ctypes.c_uint), ("iItem", ctypes.c_int), ("iSubItem", ctypes.c_int),
                ("state", ctypes.c_uint), ("stateMask", ctypes.c_uint),
                ("pszText", ctypes.c_void_p), ("cchTextMax", ctypes.c_int)]


def e_excecao(*textos):
    """True se algum dos textos contem alguma das palavras da lista EXCECOES."""
    return any(e.lower() in (t or "").lower() for e in EXCECOES for t in textos)


def nome_do_programa(h):
    """Nome do .exe dono da janela (ex.: 'discord.exe'), ou '' se nao der pra ler."""
    try:
        _, pid = win32process.GetWindowThreadProcessId(h)
        proc = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not proc:
            return ""
        buf = ctypes.create_unicode_buffer(520)
        tam = wintypes.DWORD(520)
        ok = k32.QueryFullProcessImageNameW(proc, 0, buf, ctypes.byref(tam))
        k32.CloseHandle(proc)
        return os.path.basename(buf.value).lower() if ok else ""
    except Exception:
        return ""


def nome_do_icone(lv, proc, mem, i):
    """Le o nome que aparece embaixo do icone (pedindo ao Explorer, como na posicao)."""
    item = LVITEM(1, i, 0, 0, 0, mem + 256, 260)  # 1 = LVIF_TEXT
    k32.WriteProcessMemory(proc, mem + 64, ctypes.byref(item), ctypes.sizeof(item), None)
    win32gui.SendMessage(lv, LVM_GETITEMTEXTW, i, mem + 64)
    buf = ctypes.create_unicode_buffer(260)
    k32.ReadProcessMemory(proc, mem + 256, ctypes.byref(buf), ctypes.sizeof(buf), None)
    return buf.value


def achar_lista_de_icones():
    progman = win32gui.FindWindow("Progman", None)
    defview = win32gui.FindWindowEx(progman, 0, "SHELLDLL_DefView", None)
    if not defview:  # as vezes a lista fica dentro de uma janela WorkerW
        achados = []

        def cb(h, _):
            if win32gui.GetClassName(h) == "WorkerW":
                d = win32gui.FindWindowEx(h, 0, "SHELLDLL_DefView", None)
                if d:
                    achados.append(d)
            return True

        win32gui.EnumWindows(cb, None)
        defview = achados[0] if achados else 0
    if not defview:
        return 0
    return win32gui.FindWindowEx(defview, 0, "SysListView32", None)


def icone_visivel(x, y):
    """True se o ponto esta mostrando a area de trabalho (nenhuma janela por cima)."""
    try:
        h = win32gui.WindowFromPoint((x, y))
        raiz = win32gui.GetAncestor(h, 2)  # 2 = GA_ROOT
        return win32gui.GetClassName(raiz) in ("Progman", "WorkerW", "TkTopLevel")
    except Exception:
        return True


def ler_icones():
    """Lista de plataformas: um icone da area de trabalho que esteja visivel na tela principal."""
    icones = []
    try:
        lv = achar_lista_de_icones()
        if not lv:
            return icones
        n = win32gui.SendMessage(lv, LVM_GETITEMCOUNT, 0, 0)
        _, pid = win32process.GetWindowThreadProcessId(lv)
        proc = k32.OpenProcess(PROCESS_VM_OPERATION | PROCESS_VM_READ | PROCESS_VM_WRITE,
                               False, pid)
        if not proc:
            return icones
        mem = k32.VirtualAllocEx(proc, None, 1024, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)
        try:
            for i in range(n):
                r = wintypes.RECT(LVIR_ICON, 0, 0, 0)
                k32.WriteProcessMemory(proc, mem, ctypes.byref(r), ctypes.sizeof(r), None)
                win32gui.SendMessage(lv, LVM_GETITEMRECT, i, mem)
                k32.ReadProcessMemory(proc, mem, ctypes.byref(r), ctypes.sizeof(r), None)
                esq, topo = win32gui.ClientToScreen(lv, (r.left, r.top))
                dir_, base = win32gui.ClientToScreen(lv, (r.right, r.bottom))
                if esq < 0 or topo < 0 or dir_ > TELA_W or base > TELA_H:
                    continue  # esta em outro monitor
                if not icone_visivel((esq + dir_) // 2, topo + 4):
                    continue  # tem janela por cima
                nome = nome_do_icone(lv, proc, mem, i)
                if EXCECOES and e_excecao(nome):
                    continue  # icone na lista de excecoes
                icones.append({"tipo": "icone", "hwnd": None, "rect": (esq, topo, dir_, base),
                               "nome": nome})
        finally:
            k32.VirtualFreeEx(proc, mem, 0, MEM_RELEASE)
            k32.CloseHandle(proc)
    except Exception as e:
        print("Nao consegui ler os icones do desktop:", e)
    return icones


# ---------------- janelas e chao ----------------
def recortar(rect):
    """Corta o retangulo pra ficar so dentro da tela principal (na horizontal)."""
    esq, topo, dir_, base = rect
    return (max(0, esq), topo, min(TELA_W, dir_), base)


def janela_na_tela(rect):
    esq, topo, dir_, base = recortar(rect)
    return dir_ - esq >= 150 and topo < TELA_H - 60 and base > 40


def janela_escondida(h):
    """Janelas 'fantasma' (apps da loja minimizados, etc.) contam como escondidas."""
    v = ctypes.c_int(0)
    try:
        ctypes.windll.dwmapi.DwmGetWindowAttribute(h, 14, ctypes.byref(v), ctypes.sizeof(v))
    except Exception:
        pass
    return v.value != 0


def listar_janelas():
    res = []

    def cb(h, _):
        if not win32gui.IsWindowVisible(h) or win32gui.IsIconic(h):
            return True
        if not win32gui.GetWindowText(h):
            return True
        if win32gui.GetClassName(h) in IGNORAR or janela_escondida(h):
            return True
        if EXCECOES and e_excecao(win32gui.GetWindowText(h), nome_do_programa(h)):
            return True
        rect = win32gui.GetWindowRect(h)
        if rect[2] - rect[0] < 150 or rect[3] - rect[1] < 80:
            return True
        if not janela_na_tela(rect):
            return True
        res.append({"tipo": "janela", "hwnd": h, "rect": rect,
                    "nome": win32gui.GetWindowText(h), "classe": win32gui.GetClassName(h)})
        return True

    win32gui.EnumWindows(cb, None)
    return res


def chao():
    """O 'chao': o topo da barra de tarefas (area de trabalho util termina ali)."""
    r = wintypes.RECT()
    ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0)  # SPI_GETWORKAREA
    return {"tipo": "chao", "hwnd": None, "rect": (r.left, r.bottom, r.right, r.bottom + 40),
            "nome": "barra de tarefas"}


def rect_atual(p):
    """Janelas se mexem, entao pergunta de novo. Icones e chao usam o retangulo guardado."""
    if p["hwnd"] is None:
        return p["rect"]
    h = p["hwnd"]
    if not win32gui.IsWindow(h) or not win32gui.IsWindowVisible(h) or win32gui.IsIconic(h):
        return None
    rect = win32gui.GetWindowRect(h)
    return rect if janela_na_tela(rect) else None


def mesma(a, b):
    if not a or not b or a["tipo"] != b["tipo"]:
        return False
    if a["tipo"] == "janela":
        return a["hwnd"] == b["hwnd"]
    return a["rect"] == b["rect"]


def descrever(p):
    return f"{p['tipo']} '{p.get('nome', '')[:40]}'"


def na_faixa(ini, fim, h=None):
    """True se a hora h (agora, se omitida) esta na faixa ini..fim (pode passar da meia-noite)."""
    h = time.localtime().tm_hour if h is None else h
    return (ini <= h < fim) if ini < fim else (h >= ini or h < fim)


def e_pasta(nome):
    return bool(nome) and nome.strip().lower() in [x.strip().lower() for x in PASTAS]


def titulo_da_pasta(j, nome):
    """A janela j e o Explorer aberto na pasta 'nome'? O titulo pode ser so o nome ("zelda"),
    ter o programa depois ("zelda - Explorador de Arquivos") ou ser o caminho inteiro."""
    if j.get("classe") != "CabinetWClass":
        return False
    t = j.get("nome", "").strip().lower()
    nome = nome.strip().lower()
    primeira_parte = re.split(r"\s[-\u2013\u2014]\s", t)[0].strip()
    return t == nome or primeira_parte == nome or t.endswith("\\" + nome)


def centro_do_relogio():
    """x do relogio da barra de tarefas. Se nao achar, chuta o cantinho direito da tela."""
    try:
        barra = win32gui.FindWindow("Shell_TrayWnd", None)
        area = win32gui.FindWindowEx(barra, 0, "TrayNotifyWnd", None)
        relogio = win32gui.FindWindowEx(area, 0, "TrayClockWClass", None)
        if relogio:
            esq, _, dir_, _ = win32gui.GetWindowRect(relogio)
            if 30 < dir_ - esq < 250 and esq > TELA_W / 2:
                return (esq + dir_) / 2
    except Exception:
        pass
    return TELA_W - 95


# ---------------- sprites ----------------
# A spritesheet tem 4 colunas x 8 linhas de quadros 32x32:
#   linha 0 = andando pra frente   linha 1 = andando pra direita
#   linha 2 = andando pra tras     linha 3 = andando pra esquerda
#   linha 4 = sentado              linha 5 = sentado lambendo a pata
#   linha 6 = deitando             linha 7 = dormindo em bolinha (cols 0-1)
Q = 32
# paletas (escuro, medio, claro) pra recolorir o gato
PALETAS = {
    "laranja": ((70, 35, 15), (215, 125, 45), (255, 225, 175)),
    "preto": ((12, 12, 16), (55, 55, 65), (150, 150, 160)),
    "branco": ((95, 85, 95), (215, 210, 215), (255, 255, 255)),
}


def recolorir(im, nome):
    """Troca as cores do gato mantendo luz e sombra. 'cinza' deixa o sprite original."""
    pal = PALETAS.get(nome)
    if not pal:
        return im
    escuro, medio, claro = pal
    r, g, b, a = im.split()
    cinza = Image.merge("RGB", (r, g, b)).convert("L")
    opacos = [v for v, al in zip(cinza.tobytes(), a.tobytes()) if al >= 128]
    lo, hi = min(opacos), max(opacos)  # estica o contraste so da parte opaca
    cinza = cinza.point(lambda v: max(0, min(255, int((v - lo) * 255 / max(1, hi - lo)))))
    cor = ImageOps.colorize(cinza, black=escuro, white=claro, mid=medio)
    cor.putalpha(a)
    return cor


sheet = recolorir(Image.open(SPRITESHEET).convert("RGBA"), COR_GATO)
_cache = {}


def desenhar_zzz(im, zs, escala):
    """Desenha 1 a 3 letras 'z' subindo no canto de cima do quadro."""
    d = ImageDraw.Draw(im)
    try:
        fonte = ImageFont.truetype("arialbd.ttf", 4 * escala + 2)
    except Exception:
        fonte = ImageFont.load_default()
    for i, letra in enumerate("zzZ"[:zs]):
        pos = (int((19 + i * 4) * escala * GORDURA), (12 - i * 4) * escala)
        try:
            d.text(pos, letra, font=fonte, fill=(255, 255, 255, 255),
                   stroke_width=1, stroke_fill=(70, 50, 40, 255))
        except Exception:
            d.text(pos, letra, font=fonte, fill=(255, 255, 255, 255))


def montar(linha, col, escala, zs=0):
    """Recorta o quadro, aumenta sem borrar e troca o fundo transparente pela cor-chave."""
    im = sheet.crop((col * Q, linha * Q, col * Q + Q, linha * Q + Q))
    im = im.resize((int(Q * GORDURA * escala), Q * escala), Image.NEAREST)
    if zs:
        desenhar_zzz(im, zs, escala)
    mascara = im.split()[3].point(lambda a: 255 if a >= 128 else 0)  # tira a sombra fraquinha
    fundo = Image.new("RGB", im.size, CHAVE_RGB)
    fundo.paste(im.convert("RGB"), mask=mascara)
    return fundo


def imagem(linha, col, escala, zs=0):
    chave = (linha, col, escala, zs)
    if chave not in _cache:
        _cache[chave] = ImageTk.PhotoImage(montar(linha, col, escala, zs))
    return _cache[chave]


# ---------------- botoes do anel (desenhados por codigo, estilo vidrinho azul) ----------------
CLARO = (238, 241, 248, 255)


def _g_peixe(d, b, cor, det):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    cy = (y0 + y1) / 2
    d.ellipse((x0, y0 + 0.2 * h, x0 + 0.78 * w, y1 - 0.2 * h), fill=cor)
    d.polygon([(x0 + 0.62 * w, cy), (x1, y0 + 0.12 * h), (x1, y1 - 0.12 * h)], fill=cor)
    r = 0.05 * w
    d.ellipse((x0 + 0.17 * w - r, cy - 0.08 * h - r, x0 + 0.17 * w + r, cy - 0.08 * h + r),
              fill=det)


def _g_leite(d, b, cor, det):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    d.polygon([(x0 + 0.12 * w, y0), (x1 - 0.12 * w, y0),
               (x1 - 0.25 * w, y1), (x0 + 0.25 * w, y1)], fill=cor)
    d.rectangle((x0 + 0.2 * w, y0 + 0.25 * h, x1 - 0.2 * w, y0 + 0.4 * h), fill=det)


def _g_novelo(d, b, cor, det):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    lw = max(2, int(0.07 * w))
    d.ellipse((x0, y0, x1, y1), fill=cor)
    # tres fios diagonais atravessando a bolinha de la
    cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, w / 2
    ux, uy = math.cos(math.radians(-40)), math.sin(math.radians(-40))  # direcao dos fios
    nx, ny = -uy, ux                                                   # perpendicular
    for off in (-0.45, 0.0, 0.45):
        o = off * r
        meio = math.sqrt(max(0.0, r * r - o * o)) * 0.97
        px, py = cx + nx * o, cy + ny * o
        d.line((px - ux * meio, py - uy * meio, px + ux * meio, py + uy * meio), fill=det, width=lw)


def _g_rato(d, b, cor, det):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    r = 0.16 * w
    for ex in (0.42, 0.66):
        d.ellipse((x0 + ex * w - r, y0 + 0.2 * h - r, x0 + ex * w + r, y0 + 0.2 * h + r), fill=cor)
    d.ellipse((x0 + 0.03 * w, y0 + 0.28 * h, x0 + 0.85 * w, y1 - 0.02 * h), fill=cor)
    d.arc((x0 + 0.65 * w, y0 + 0.3 * h, x1 + 0.1 * w, y0 + 0.95 * h), 270, 70, fill=cor,
          width=max(2, int(0.07 * w)))
    for px, py, pr in ((0.1, 0.68, 0.05), (0.3, 0.55, 0.045)):
        d.ellipse((x0 + px * w - pr * w, y0 + py * h - pr * w, x0 + px * w + pr * w,
                   y0 + py * h + pr * w), fill=det)


def _g_pc(d, b, cor, det):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    cx = (x0 + x1) / 2
    d.rounded_rectangle((x0, y0, x1, y0 + 0.72 * h), radius=0.08 * w, fill=cor)
    d.rectangle((x0 + 0.1 * w, y0 + 0.1 * h, x1 - 0.1 * w, y0 + 0.62 * h), fill=det)
    d.rectangle((cx - 0.08 * w, y0 + 0.72 * h, cx + 0.08 * w, y0 + 0.88 * h), fill=cor)
    d.rounded_rectangle((x0 + 0.25 * w, y0 + 0.86 * h, x1 - 0.25 * w, y1), radius=0.05 * w, fill=cor)


def _g_x(d, b, cor, det):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    lw = int(0.2 * w)
    pts = [((x0 + 0.1 * w, y0 + 0.1 * h), (x1 - 0.1 * w, y1 - 0.1 * h)),
           ((x1 - 0.1 * w, y0 + 0.1 * h), (x0 + 0.1 * w, y1 - 0.1 * h))]
    for (ax, ay), (bx, by) in pts:
        d.line((ax, ay, bx, by), fill=cor, width=lw)
        for ex, ey in ((ax, ay), (bx, by)):
            d.ellipse((ex - lw / 2, ey - lw / 2, ex + lw / 2, ey + lw / 2), fill=cor)


def _g_generico(emoji, nome):
    """Item que voce inventou: tenta o emoji colorido; se nao der, usa a inicial do nome."""
    def g(d, b, cor, det):
        x0, y0, x1, y1 = b
        centro = ((x0 + x1) / 2, (y0 + y1) / 2)
        try:
            fonte = ImageFont.truetype("seguiemj.ttf", int(y1 - y0))
            if cor[3] == 255:  # so desenha na passada principal, nao na sombra
                d.text(centro, emoji, font=fonte, embedded_color=True, anchor="mm")
            return
        except Exception:
            pass
        try:
            try:
                fonte = ImageFont.truetype("arialbd.ttf", int(y1 - y0))
            except Exception:
                fonte = ImageFont.load_default(size=int(y1 - y0))
            d.text(centro, nome[:1].upper(), font=fonte, fill=cor, anchor="mm")
        except Exception:
            d.text(centro, nome[:1].upper(), fill=cor)
    return g


def _g_ponto(d, b, cor, det):
    """Icone do pontinho vermelho: um anel claro com o ponto vermelho no meio."""
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    d.ellipse((x0 + 0.05 * w, y0 + 0.05 * h, x1 - 0.05 * w, y1 - 0.05 * h), fill=cor)
    miolo = (230, 40, 40, 255) if cor[3] == 255 else cor
    d.ellipse((cx - 0.28 * w, cy - 0.28 * h, cx + 0.28 * w, cy + 0.28 * h), fill=miolo)


GLIFOS = {"🐟": _g_peixe, "🥛": _g_leite, "🧶": _g_novelo, "🐭": _g_rato,
          "💻": _g_pc, "🖥": _g_pc, "❌": _g_x, "🔴": _g_ponto}
TONS = {  # (borda, topo, base, brilho de baixo)
    "azul": ((25, 62, 168), (125, 182, 250), (18, 82, 205), (120, 230, 255)),
    "vermelho": ((150, 25, 35), (250, 155, 145), (205, 35, 40), (255, 200, 150)),
}


def desenhar_botao(diam, emoji, tom="azul", hover=False, nome=""):
    """Bolinha de vidro: borda escura, degrade azul, brilho em cima e luz embaixo."""
    SS = 4
    S = diam * SS
    borda, topo, base, brilho = TONS[tom]
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((0, 0, S - 1, S - 1), fill=borda + (255,))

    # degrade do miolo
    grad = Image.new("RGBA", (S, S))
    gd = ImageDraw.Draw(grad)
    for y in range(S):
        t = y / (S - 1)
        cor = [topo[i] + (base[i] - topo[i]) * t for i in range(3)]
        if t > 0.7:  # luz azul-clarinha na beirada de baixo
            k = ((t - 0.7) / 0.3) ** 1.5 * 0.75
            cor = [cor[i] + (brilho[i] - cor[i]) * k for i in range(3)]
        gd.line((0, y, S, y), fill=tuple(int(c) for c in cor) + (255,))
    miolo = Image.new("L", (S, S), 0)
    m = int(S * 0.06)
    ImageDraw.Draw(miolo).ellipse((m, m, S - m - 1, S - m - 1), fill=255)
    im.paste(grad, mask=miolo)

    # brilho branco de vidro na parte de cima
    bx0, by0, bx1, by1 = 0.15 * S, 0.07 * S, 0.85 * S, 0.50 * S
    forma = Image.new("L", (S, S), 0)
    ImageDraw.Draw(forma).ellipse((bx0, by0, bx1, by1), fill=255)
    fade = Image.new("L", (S, S), 0)
    fd = ImageDraw.Draw(fade)
    for y in range(int(by0), int(by1) + 1):
        k = (y - by0) / (by1 - by0)
        fd.line((0, y, S, y), fill=int(215 * (1 - k) + 25))
    gloss = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    gloss.putalpha(ImageChops.multiply(forma, fade))
    im = Image.alpha_composite(im, gloss)

    # desenho do icone: sombrinha azul e depois o cinza-claro por cima
    glifo = GLIFOS.get(emoji[:1]) or _g_generico(emoji, nome)
    caixa = (0.27 * S, 0.27 * S, 0.73 * S, 0.73 * S)
    for desloc, cor, det in ((0.03 * S, (8, 30, 100, 150), (8, 30, 100, 150)),
                             (0.0, CLARO, (40, 90, 200, 255))):
        camada = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        glifo(ImageDraw.Draw(camada), (caixa[0], caixa[1] + desloc, caixa[2], caixa[3] + desloc),
              cor, det)
        im = Image.alpha_composite(im, camada)

    im = im.resize((diam, diam), Image.LANCZOS)
    # borda suave: mistura com a cor da borda e depois troca o fundo pela cor-chave
    comp = Image.alpha_composite(Image.new("RGBA", im.size, borda + (255,)), im).convert("RGB")
    if hover:
        comp = ImageEnhance.Brightness(comp).enhance(1.12)
    mascara = im.split()[3].point(lambda a: 255 if a >= 90 else 0)
    saida = Image.new("RGB", im.size, CHAVE_RGB)
    saida.paste(comp, mask=mascara)
    return saida


def desenhar_ponto():
    """O pontinho vermelho que segue o mouse (circulos de pixel, sem borda suave)."""
    S = 24
    im = Image.new("RGB", (S, S), CHAVE_RGB)
    d = ImageDraw.Draw(im)
    d.ellipse((2, 2, 21, 21), fill=(120, 0, 0))
    d.ellipse((5, 5, 18, 18), fill=(220, 20, 20))
    d.ellipse((8, 8, 15, 15), fill=(255, 90, 90))
    d.ellipse((10, 10, 13, 13), fill=(255, 230, 230))
    return im


def desenhar_coracao(escala):
    """Coracaozinho de pixel art (rosa com contorno), pronto pra fundo transparente."""
    forma = [".XX.XX.", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."]
    W, H = 9, 8
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = im.load()
    cheio = {(c + 1, r + 1) for r, lin in enumerate(forma) for c, ch in enumerate(lin) if ch == "X"}
    for x, y in cheio:
        px[x, y] = (255, 95, 130, 255)
    px[2, 2] = (255, 205, 215, 255)  # brilhinho
    for y in range(H):
        for x in range(W):
            if (x, y) not in cheio and any((x + dx, y + dy) in cheio
                                           for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                px[x, y] = (150, 30, 65, 255)
    im = im.resize((W * escala, H * escala), Image.NEAREST)
    saida = Image.new("RGB", im.size, CHAVE_RGB)
    saida.paste(im.convert("RGB"), mask=im.split()[3])
    return saida


# ---------------- o gato ----------------
root = tk.Tk()
root.overrideredirect(True)
root.attributes("-topmost", True)
root.attributes("-transparentcolor", CHAVE)
root.configure(bg=CHAVE)

gato = tk.Label(root, bg=CHAVE, bd=0, padx=0, pady=0, highlightthickness=0)
gato.pack()

est = {"modo": "parado", "plat": None, "frac": 0.5, "acorda": 0.0,
       "x": 100.0, "y": 100.0, "item": None, "escala": ESCALA_MIN,
       "pose": "bolinha", "ultimo": None, "desde": 0.0, "vy": 0.0, "arrasto": None,
       "proximo_extra": 0.0, "acao": None, "acao_ini": 0.0, "acao_fim": 0.0,
       "fala_ate": 0.0, "proxima_fala": time.time() + 60.0,
       "carinho": False, "carinho_fim": 0.0, "tremer": 0, "t_ant": time.time(),
       "entrar": None, "pasta": None, "pasta_prox": 0.0, "dentro_desde": 0.0,
       "alarme": False, "prox_alarme": 0.0, "pasta_vistos": None,
       "turbo": 1.0, "zoom_n": 0, "curioso": False, "laser": None}
afago = {"dist": 0.0, "x": None, "y": None, "t": 0.0}  # contando o vai e vem do mouse
itens = []                      # itens que ainda nao foram comidos
sig = {"ids": None, "prox": 0, "pendente": False, "novas": set()}  # pra perceber janelas abrindo/fechando

# balaozinho de fala
balao = tk.Toplevel(root)
balao.overrideredirect(True)
balao.attributes("-topmost", True)
balao_texto = tk.Label(balao, bg="#fffbe6", fg="#3a2a20", font=("Segoe UI", 10),
                       padx=8, pady=3, bd=1, relief="solid")
balao_texto.pack()
balao.update_idletasks()
try:  # o balao nunca rouba o foco de quem esta digitando em outro programa
    _h = ctypes.windll.user32.GetParent(balao.winfo_id())
    win32gui.SetWindowLong(_h, -20, win32gui.GetWindowLong(_h, -20) | 0x08000000 | 0x80)
except Exception:
    pass
balao.withdraw()


def largura_gato():
    return int(Q * GORDURA * est["escala"])


def altura_gato():
    return Q * est["escala"]


def posicionar_balao():
    balao.update_idletasks()
    bw, bh = balao.winfo_reqwidth(), balao.winfo_reqheight()
    x = est["x"] + largura_gato() / 2 - bw / 2
    y = est["y"] + 10 * est["escala"] - bh - 4  # logo acima da cabecinha
    balao.geometry(f"+{int(max(0, min(TELA_W - bw, x)))}+{int(max(0, y))}")


def falar(texto, segundos=3.0):
    if not FALAS_LIGADAS:
        return
    balao_texto.configure(text=texto)
    est["fala_ate"] = time.time() + segundos
    posicionar_balao()
    balao.deiconify()
    balao.attributes("-topmost", True)


def set_quadro(linha, col, zs=0):
    chave = (linha, col, zs, est["escala"])
    if est["ultimo"] == chave:
        return
    est["ultimo"] = chave
    gato.configure(image=imagem(linha, col, est["escala"], zs))


def ajustar_tamanho(p):
    l0, a0 = largura_gato(), altura_gato()
    if p["tipo"] == "janela":
        esq, _, dir_, _ = recortar(rect_atual(p) or p["rect"])
        est["escala"] = max(ESCALA_MIN, min(ESCALA_MAX, (dir_ - esq) // 450 + 1))
    else:
        est["escala"] = ESCALA_MIN
    # ao mudar de tamanho, mantem os pezinhos e o centro no mesmo lugar (sem "pulo")
    est["x"] += (l0 - largura_gato()) / 2
    est["y"] += a0 - altura_gato()


def fator_sono():
    """De noite (NOITE no relogio do PC) o gato dorme FATOR_NOITE vezes mais."""
    h = time.localtime().tm_hour
    ini, fim = NOITE
    noite = (h >= ini or h < fim) if ini > fim else (ini <= h < fim)
    return FATOR_NOITE if noite else 1


def tempo_de_sono(p):
    return random.uniform(*(SONO_ICONE if p["tipo"] == "icone" else SONO_JANELA)) * fator_sono()


def escolher():
    """Escolhe um lugar novo (ou vai atras de um item, se tiver) e comeca a andar."""
    sig["pendente"] = False
    est["alarme"] = False
    if itens:
        ir_ate_item(itens[0])
        return
    plats = listar_janelas() + ler_icones() + [chao()]
    outros = [p for p in plats if not mesma(p, est["plat"])] or plats
    pastas = [p for p in outros if p["tipo"] == "icone" and e_pasta(p.get("nome"))]
    est["entrar"] = None
    est["curioso"] = False
    est["turbo"], est["zoom_n"] = 1.0, 0
    novas, sig["novas"] = sig["novas"], set()
    p = None
    if novas and random.random() < CURIOSO_CHANCE:  # janela nova: vai espiar
        candidatas = [q for q in outros if q["tipo"] == "janela" and q["hwnd"] in novas]
        if candidatas:
            p = random.choice(candidatas)
            est["curioso"] = True
    if p is None and random.random() < ZOOMIES_CHANCE * (2 if fator_sono() > 1 else 1):
        p = chao()  # corrida louca de um lado pro outro da barra de tarefas
        est["turbo"], est["zoom_n"] = 3.0, random.randint(3, 6)
        falar(random.choice(FALAS_ZOOM), 2.0)
        log("corrida louca!")
    if p is None:
        if pastas and random.random() < PASTA_CHANCE:
            p = random.choice(pastas)
            est["entrar"] = p["nome"]  # vai la pra entrar na pasta
        else:
            p = random.choice(outros)
    est["plat"] = p
    est["frac"] = random.uniform(0.1, 0.9) if p["tipo"] != "icone" else 0.5
    ajustar_tamanho(p)
    est["modo"] = "andando"
    log(f"indo pra {descrever(p)}")


def sentar():
    est["modo"] = "sentando"
    est["desde"] = time.time()  # quando chegou no lugar
    est["acorda"] = time.time() + 0.8
    if est["alarme"]:  # chegou no relogio: hora de mandar dormir
        est["alarme"] = False
        texto = random.choice(FALAS_ALARME).format(hora=time.strftime("%H:%M"))
        log(f"ALARME: {texto}")
        falar(texto, 8)
        tocar_som("alarme")


def dormir():
    t = tempo_de_sono(est["plat"])
    est["modo"] = "dormindo"
    est["pose"] = random.choice(["bolinha", "deitado"])
    est["acorda"] = time.time() + t
    agendar_extra()
    log(f"dormindo por {t:.0f}s em {descrever(est['plat'])}")


def agendar_extra():
    est["proximo_extra"] = time.time() + random.uniform(*EXTRAS) * fator_sono()


def iniciar_extra(acao=None):
    """Uma gracinha no meio do sono: se lamber, se esticar ou olhar em volta."""
    acao = acao or random.choice(["lamber", "esticar", "olhar"])
    est["modo"] = "extra"
    est["acao"] = acao
    est["acao_ini"] = time.time()
    est["acao_fim"] = time.time() + {"lamber": 3.0, "esticar": 2.5, "olhar": 3.0}[acao]
    log(f"gracinha: {acao}")


def acordar(motivo):
    """Acorda com calma: ele se levanta (senta) um instante antes de sair andando."""
    if est["modo"] == "levantando":
        return
    if est["modo"] in ("dormindo", "sentando", "extra"):
        log(f"acordou ({motivo})")
        est["modo"] = "levantando"
        est["acorda"] = time.time() + 0.7
    else:
        escolher()


def alvo_xy(rect):
    larg, alt = largura_gato(), altura_gato()
    esq, topo, dir_, _ = recortar(rect)
    x = esq + (dir_ - esq - larg) * est["frac"]
    y = topo - alt + 4 * est["escala"]  # pezinhos um pouco dentro da borda
    # janela maximizada (ou colada no topo da tela): o gato fica na barra de cima
    y = max(y, -10 * est["escala"])
    return x, y


def seguir(tx, ty, vel):
    """Vai devagar ate (tx, ty): comeca e termina de leve e nunca passa de VEL_SEGUIR x a
    velocidade de andar. Usado quando o lugar do gato se mexe (janela arrastada, etc.)."""
    dx, dy = tx - est["x"], ty - est["y"]
    dist = (dx * dx + dy * dy) ** 0.5
    if dist < 1:
        est["x"], est["y"] = tx, ty
        return
    passo_ = min(dist, max(1.5, min(dist * 0.12, vel * VEL_SEGUIR)))
    est["x"] += dx / dist * passo_
    est["y"] += dy / dist * passo_


def soltar():
    """Larga o gato: ele cai (ou sobe um pouquinho) ate o lugar mais proximo dos pezinhos."""
    centro = est["x"] + largura_gato() / 2
    pes = est["y"] + altura_gato() - 4 * est["escala"]
    tol = 20 * est["escala"]  # se os pezinhos estiverem so um pouco dentro da janela, ele sobe
    candidatos = []
    for p in listar_janelas() + ler_icones() + [chao()]:
        esq, topo, dir_, _ = recortar(p["rect"])
        if esq <= centro <= dir_ and topo >= pes - tol:
            candidatos.append((topo, p))
    p = min(candidatos, key=lambda c: c[0])[1] if candidatos else chao()
    ajustar_tamanho(p)
    larg = largura_gato()
    esq, _, dir_, _ = recortar(p["rect"])
    if p["tipo"] == "icone":
        est["frac"] = 0.5
    else:  # cai no mesmo ponto em que foi solto
        est["frac"] = min(1.0, max(0.0, (est["x"] - esq) / max(1, dir_ - esq - larg)))
    est["plat"] = p
    est["vy"] = 0.0
    est["alarme"] = False
    est["curioso"] = False
    est["turbo"], est["zoom_n"] = 1.0, 0
    # soltou em cima do icone de uma das PASTAS? entao ele cai la dentro
    est["entrar"] = p["nome"] if p["tipo"] == "icone" and e_pasta(p.get("nome")) else None
    est["modo"] = "caindo"
    tocar_som("soltar")
    log(f"soltaram o gato: caindo em {descrever(p)}")


# ---------------- itens ----------------
def posicionar_item(it):
    if it.get("estado"):  # sendo empurrado ou caindo: tem posicao propria
        mover_item_solto(it)
        it["win"].geometry(f"+{int(it['x'])}+{int(it['y'])}")
        return
    rect = rect_atual(it["plat"])
    if rect is None:  # a janela do item sumiu: ele cai no chao
        it["plat"] = chao()
        rect = it["plat"]["rect"]
    esq, topo, dir_, _ = recortar(rect)
    x = esq + (dir_ - esq - it["w"]) * it["frac"]
    y = topo - it["h"] + it["h"] * 0.2
    if y < 0:
        y = topo + 4
    it["win"].geometry(f"+{int(x)}+{int(y)}")


def dar_item(nome):
    log(f"ganhou {nome}")
    p = est["plat"]
    if not p or p["tipo"] == "icone" or rect_atual(p) is None:
        p = chao()
    win = tk.Toplevel(root)
    win.overrideredirect(True)
    win.attributes("-topmost", True)
    win.attributes("-transparentcolor", CHAVE)
    win.configure(bg=CHAVE)
    tk.Label(win, text=ITENS[nome], bg=CHAVE, fg="white", font=("Segoe UI Emoji", 28)).pack()
    win.update_idletasks()
    it = {"win": win, "w": win.winfo_reqwidth(), "h": win.winfo_reqheight(),
          "plat": p, "frac": random.uniform(0.15, 0.85), "empurrou": False, "estado": None}
    itens.append(it)
    posicionar_item(it)
    if est["item"] is None and est["modo"] not in ("comendo", "segurado", "caindo"):
        ir_ate_item(it)


def ir_ate_item(it):
    est["alarme"] = False
    est["entrar"] = None
    est["curioso"] = False
    est["turbo"], est["zoom_n"] = 1.0, 0
    est["item"] = it
    est["plat"] = it["plat"]
    est["frac"] = it["frac"]
    ajustar_tamanho(it["plat"])
    est["modo"] = "andando"


def comer_item():
    it = est["item"]
    est["item"] = None
    itens.remove(it)
    it["win"].destroy()
    log("comeu o item")
    falar(random.choice(FALAS_COMER), 2.5)
    tocar_som("comer")
    est["modo"] = "comendo"
    est["acorda"] = time.time() + TEMPO_COMENDO


def depois_de_comer():
    if itens:
        ir_ate_item(itens[0])
    else:
        sentar()


# ---------------- anel de bolinhas (o menu) ----------------
# Botoes: (nome que aparece, emoji, tom, chave em ITENS). O ultimo fecha o gato.
BOTOES = [(nome.split(" ", 1)[-1], emoji, "azul", nome) for nome, emoji in ITENS.items()]
BOTOES.append(("pontinho vermelho", "🔴", "azul", "__laser__"))
BOTOES.append(("fechar o gato", "❌", "vermelho", None))
ANEL_JANELA = 2 * (ANEL_R + ANEL_DH // 2 + 4)  # lado da janela transparente do anel
ANEL_TOPO = 24                                  # espaco em cima pro nome do botao
anel = {"aberto": False, "fechando": False, "t0": 0.0, "t_fecha": 0.0, "angulo": -90.0,
        "omega": 0.0, "hover": None, "ultimo_uso": 0.0, "agora_ant": time.time(),
        "win": None, "cv": None, "imgs": [], "rotulo": None, "fundo_rotulo": None}


def sem_foco(top, atravessar=False):
    """Faz a janela nao roubar o foco de quem esta digitando em outro programa.
    Com atravessar=True os cliques passam direto por ela (ela so enfeita)."""
    try:
        top.update_idletasks()
        h = ctypes.windll.user32.GetParent(top.winfo_id())
        estilo = 0x08000000 | 0x80 | (0x20 if atravessar else 0)
        win32gui.SetWindowLong(h, -20, win32gui.GetWindowLong(h, -20) | estilo)
    except Exception:
        pass


def criar_anel():
    win = tk.Toplevel(root)
    win.overrideredirect(True)
    win.attributes("-topmost", True)
    win.attributes("-transparentcolor", CHAVE)
    win.configure(bg=CHAVE)
    cv = tk.Canvas(win, width=ANEL_JANELA, height=ANEL_JANELA + ANEL_TOPO, bg=CHAVE,
                   highlightthickness=0, bd=0)
    cv.pack()
    sem_foco(win)
    for i, (rotulo, emoji, tom, _) in enumerate(BOTOES):
        normal = ImageTk.PhotoImage(desenhar_botao(ANEL_D, emoji, tom, nome=rotulo))
        grande = ImageTk.PhotoImage(desenhar_botao(ANEL_DH, emoji, tom, hover=True, nome=rotulo))
        item = cv.create_image(0, 0, image=normal)
        cv.tag_bind(item, "<Enter>", lambda e, i=i: anel_hover(i))
        cv.tag_bind(item, "<Leave>", lambda e: anel_hover(None))
        cv.tag_bind(item, "<Button-1>", lambda e, i=i: anel_clique(i))
        anel["imgs"].append((normal, grande, item))
    anel["fundo_rotulo"] = cv.create_rectangle(0, 0, 0, 0, fill="#1c3f9e", outline="#8fb8ff",
                                               state="hidden")
    anel["rotulo"] = cv.create_text(ANEL_JANELA // 2, 11, text="", fill="white",
                                    font=("Segoe UI", 9, "bold"), state="hidden")
    anel["win"], anel["cv"] = win, cv
    win.withdraw()


def anel_hover(i):
    cv = anel["cv"]
    anel["ultimo_uso"] = time.time()
    antes, anel["hover"] = anel["hover"], i
    if antes is not None and antes != i:
        cv.itemconfigure(anel["imgs"][antes][2], image=anel["imgs"][antes][0])
    if i is None:
        cv.itemconfigure(anel["rotulo"], state="hidden")
        cv.itemconfigure(anel["fundo_rotulo"], state="hidden")
        return
    normal, grande, item = anel["imgs"][i]
    cv.itemconfigure(item, image=grande)
    cv.tag_raise(item)
    cv.itemconfigure(anel["rotulo"], text=BOTOES[i][0], state="normal")
    x0, y0, x1, y1 = cv.bbox(anel["rotulo"])
    cv.coords(anel["fundo_rotulo"], x0 - 6, y0 - 2, x1 + 6, y1 + 2)
    cv.itemconfigure(anel["fundo_rotulo"], state="normal")
    cv.tag_raise(anel["fundo_rotulo"])
    cv.tag_raise(anel["rotulo"])


def anel_clique(i):
    chave = BOTOES[i][3]
    if chave is None:  # o botao vermelho fecha o gato
        root.destroy()
        return
    if chave == "__laser__":  # nao e item: liga o pontinho vermelho
        fechar_anel()
        iniciar_laser()
        return
    log(f"anel: escolheu {BOTOES[i][0]}")
    dar_item(chave)
    fechar_anel()


def abrir_anel():
    if est["modo"] in ("segurado", "caindo"):
        return
    if anel["aberto"] and not anel["fechando"]:
        fechar_anel()
        return
    if anel["win"] is None:
        criar_anel()
    agora = time.time()
    anel.update(aberto=True, fechando=False, t0=agora, omega=0.0, hover=None,
                ultimo_uso=agora, agora_ant=agora)
    anel["win"].deiconify()
    anel["win"].lift()
    anel["win"].attributes("-topmost", True)


def fechar_anel():
    if anel["aberto"] and not anel["fechando"]:
        anel["fechando"] = True
        anel["t_fecha"] = time.time()


def ease_out_back(k):
    """Sai voando um pouquinho alem do raio e volta (efeito 'elastico')."""
    c1 = 1.70158
    return 1 + (c1 + 1) * (k - 1) ** 3 + c1 * (k - 1) ** 2


def anel_tick(agora):
    if not anel["aberto"]:
        return
    dt = agora - anel["agora_ant"]
    anel["agora_ant"] = agora
    for k in ("acorda", "proximo_extra", "acao_fim", "proxima_fala"):
        est[k] += dt  # com o anel aberto o relogio do gato "congela"

    if anel["fechando"]:
        k = (agora - anel["t_fecha"]) / 0.25
        if k >= 1:  # terminou de fechar
            anel["win"].withdraw()
            anel["aberto"] = anel["fechando"] = False
            anel_hover(None)
            return
        raio, giro_extra = ANEL_R * (1 - k * k), k * 140
    else:
        k = min(1.0, (agora - anel["t0"]) / 0.4)
        raio, giro_extra = ANEL_R * ease_out_back(k), (1 - k) * 140
        if agora - anel["ultimo_uso"] > ANEL_AUTO_FECHAR:
            fechar_anel()

    # gira devagar e vai parando suavemente quando o mouse esta numa bolinha
    alvo = 0.0 if anel["hover"] is not None else ANEL_VEL
    anel["omega"] += (alvo - anel["omega"]) * 0.15
    anel["angulo"] += anel["omega"] * dt

    # a janela do anel fica na cabecinha do gato, sem sair da tela
    cx = est["x"] + largura_gato() / 2
    cy = est["y"] + 18 * est["escala"]
    gx = max(0, min(TELA_W - ANEL_JANELA, cx - ANEL_JANELA / 2))
    gy = max(0, min(TELA_H - ANEL_JANELA - ANEL_TOPO, cy - ANEL_JANELA / 2 - ANEL_TOPO))
    anel["win"].geometry(f"+{int(gx)}+{int(gy)}")

    centro_x, centro_y = ANEL_JANELA / 2, ANEL_TOPO + ANEL_JANELA / 2
    n = len(BOTOES)
    for i, (_, _, item) in enumerate(anel["imgs"]):
        ang = math.radians(anel["angulo"] + giro_extra + i * 360 / n)
        anel["cv"].coords(item, centro_x + raio * math.cos(ang), centro_y + raio * math.sin(ang))


# ---------------- carinho ----------------
corac = {"win": None, "cv": None, "imgs": [], "lista": [], "prox": 0.0, "visivel": False}


def acariciar(e):
    """Mouse passando de um lado pro outro por cima do gato (sem clicar) = carinho."""
    if est["arrasto"] or (est["modo"] not in ("dormindo", "sentando", "extra") and not est["carinho"]):
        return
    agora = time.time()
    if afago["x"] is None or agora - afago["t"] > 0.35:
        afago["dist"] = 0.0  # parou de mexer: comeca a contar de novo
    else:
        afago["dist"] += math.hypot(e.x_root - afago["x"], e.y_root - afago["y"])
    afago["x"], afago["y"], afago["t"] = e.x_root, e.y_root, agora
    if afago["dist"] >= CARINHO_DIST:
        if not est["carinho"]:
            est["carinho"] = True
            log("carinho!")
            falar(random.choice(FALAS_CARINHO), 2.5)
            tocar_som("carinho")
        est["carinho_fim"] = agora + 1.0


def criar_coracoes():
    win = tk.Toplevel(root)
    win.overrideredirect(True)
    win.attributes("-topmost", True)
    win.attributes("-transparentcolor", CHAVE)
    win.configure(bg=CHAVE)
    cv = tk.Canvas(win, width=150, height=120, bg=CHAVE, highlightthickness=0, bd=0)
    cv.pack()
    sem_foco(win)
    corac["imgs"] = [ImageTk.PhotoImage(desenhar_coracao(k)) for k in (3, 4)]
    corac["win"], corac["cv"] = win, cv
    win.withdraw()


def carinho_tick(agora):
    """Controla o fim do carinho, congela o sono do gato e solta os coracoezinhos."""
    dt = agora - est["t_ant"]
    est["t_ant"] = agora
    est["tremer"] = 0
    if est["carinho"] and (agora > est["carinho_fim"]
                           or est["modo"] not in ("dormindo", "sentando", "extra")):
        est["carinho"] = False
        afago["dist"] = 0.0
        log("fim do carinho")
    if est["carinho"]:
        for k in ("acorda", "proximo_extra", "acao_fim", "proxima_fala"):
            est[k] += dt  # durante o carinho o gato nao acorda nem sai andando
        est["tremer"] = 1 if int(agora * 14) % 2 else -1  # ronronando

    if est["carinho"] and agora > corac["prox"]:
        if corac["win"] is None:
            criar_coracoes()
        corac["prox"] = agora + 0.28
        x = random.randint(35, 125)
        item = corac["cv"].create_image(x, 112, image=random.choice(corac["imgs"]))
        corac["lista"].append({"id": item, "x": x, "t0": agora, "fase": random.random() * 6})
    if not corac["lista"]:
        if corac["visivel"]:
            corac["win"].withdraw()
            corac["visivel"] = False
        return
    if not corac["visivel"]:
        corac["win"].deiconify()
        corac["win"].lift()
        corac["visivel"] = True
    cx = est["x"] + largura_gato() / 2
    gx = max(0, min(TELA_W - 150, cx - 65))
    gy = max(0, est["y"] + 10 * est["escala"] + 20 - 120)
    corac["win"].geometry(f"+{int(gx)}+{int(gy)}")
    for h in list(corac["lista"]):
        k = (agora - h["t0"]) / 1.4
        if k >= 1:
            corac["cv"].delete(h["id"])
            corac["lista"].remove(h)
        else:
            corac["cv"].coords(h["id"], h["x"] + 8 * math.sin(k * 6 + h["fase"]), 112 - k * 100)


# ---------------- alarme do relogio ----------------
def frac_do_relogio(p):
    """Em que ponto do 'chao' (0 a 1) o gato precisa ficar pra estar em cima do relogio."""
    larg = largura_gato()
    esq, _, dir_, _ = recortar(p["rect"])
    return min(1.0, max(0.0, (centro_do_relogio() - larg / 2 - esq) / max(1, dir_ - esq - larg)))


def ir_ao_relogio():
    p = chao()
    ajustar_tamanho(p)
    frac = frac_do_relogio(p)
    log("alarme: indo ate o relogio")
    if est["modo"] == "dentro":
        aparecer(p, frac, alarme=True)  # sai da pasta direto no relogio
        return
    est["plat"], est["frac"] = p, frac
    est["entrar"] = None
    est["curioso"] = False
    est["turbo"], est["zoom_n"] = 1.0, 0
    est["alarme"] = True
    est["modo"] = "andando"


def alarme_tick(agora):
    if not ALARME_DORMIR or not na_faixa(*ALARME_DORMIR):
        est["prox_alarme"] = 0.0  # fora do horario: o primeiro aviso vem logo quando comecar
        return
    if est["prox_alarme"] == 0.0:
        est["prox_alarme"] = agora + 20
        return
    livre = est["modo"] in ("dormindo", "sentando", "extra", "dentro")
    if agora < est["prox_alarme"] or not livre or est["item"] is not None or itens:
        return
    if anel["aberto"] or est["carinho"]:
        return
    est["prox_alarme"] = agora + ALARME_INTERVALO * 60
    ir_ao_relogio()


# ---------------- pastas ----------------
def entrar_na_pasta():
    est["pasta"], est["entrar"] = est["entrar"], None
    est["modo"] = "entrando"
    est["acorda"] = time.time() + 1.2  # fica um instante la antes de sumir
    falar("vou dar uma olhada aqui dentro...", 2.0)
    log(f"entrando na pasta '{est['pasta']}'")


def esconder():
    """O gato some (esta dentro da pasta) ate voce abrir ela."""
    est["modo"] = "dentro"
    est["dentro_desde"] = time.time()
    est["pasta_prox"] = 0.0
    est["pasta_vistos"] = None
    balao.withdraw()
    est["fala_ate"] = 0.0
    root.geometry("+-6000+-6000")  # some da tela (mais seguro que withdraw/deiconify)
    log(f"o gato esta dentro da pasta '{est['pasta']}'")


def aparecer(p, frac, alarme=False):
    """O gato sai da pasta: reaparece caindo de uma alturinha em cima do lugar p."""
    est["plat"], est["frac"] = p, frac
    ajustar_tamanho(p)
    tx, ty = alvo_xy(rect_atual(p) or p["rect"])
    est["x"], est["y"] = tx, ty - 120
    est["vy"] = 0.0
    est["pasta"] = None
    est["curioso"] = False
    est["turbo"], est["zoom_n"] = 1.0, 0
    est["alarme"] = alarme
    est["modo"] = "caindo"
    sig["pendente"] = False
    root.geometry(f"+{int(est['x'])}+{int(est['y'])}")  # volta pra tela ja no lugar certo
    root.attributes("-topmost", True)


def pasta_tick(agora):
    """Dentro da pasta: espera a janela dela abrir (ou desiste depois de PASTA_MAX_MIN)."""
    if agora < est["pasta_prox"]:
        return
    est["pasta_prox"] = agora + 1
    explorer = [j for j in listar_janelas() if j.get("classe") == "CabinetWClass"]
    titulos = sorted(j["nome"] for j in explorer)
    if titulos != est["pasta_vistos"]:  # mostra no CMD o que ele esta vendo (so quando muda)
        est["pasta_vistos"] = titulos
        log(f"esperando a pasta '{est['pasta']}'. Janelas do Explorer agora: {titulos}")
    for j in explorer:
        if titulo_da_pasta(j, est["pasta"]):
            log(f"abriram a pasta '{est['pasta']}': o gato saiu de la")
            aparecer(j, random.uniform(0.2, 0.8))
            falar("tava aqui dentro!", 3.0)
            return
    if agora - est["dentro_desde"] > PASTA_MAX_MIN * 60:
        log("o gato cansou de esperar e saiu da pasta")
        aparecer(chao(), random.uniform(0.1, 0.9))
        falar("cansei de esperar...", 3.0)


# ---------------- corrida louca ----------------
def proxima_perna():
    """Chegou numa ponta: corre pro outro lado, ou para quando acabaram as voltas."""
    est["zoom_n"] -= 1
    if est["zoom_n"] > 0:
        est["frac"] = random.uniform(0.05, 0.95)
    else:
        est["turbo"] = 1.0
        falar(random.choice(FALAS_ZOOM_FIM), 2.5)
        sentar()


# ---------------- derrubar coisas ----------------
def chegar_no_item():
    """Chegou no item: ou come, ou (as vezes, se estiver numa janela) empurra da borda."""
    it = est["item"]
    if it["plat"]["tipo"] == "janela" and not it["empurrou"] and random.random() < DERRUBAR_CHANCE:
        est["modo"] = "empurrando"
        est["acao_ini"] = time.time()
        log("vai empurrar o item da borda")
    else:
        comer_item()


def iniciar_deslize(it):
    rect = rect_atual(it["plat"]) or it["plat"]["rect"]
    esq, topo, dir_, _ = recortar(rect)
    it["x"] = esq + (dir_ - esq - it["w"]) * it["frac"]
    it["y"] = topo - it["h"] + it["h"] * 0.2
    it["dir"] = -1 if it["frac"] < 0.5 else 1  # empurra pro lado da borda mais perto
    it["vy"] = 0.0
    it["estado"] = "deslizando"
    it["empurrou"] = True


def mover_item_solto(it):
    """Item empurrado: desliza ate a borda e cai (com a mesma gravidade do gato)."""
    if it["estado"] == "deslizando":
        it["x"] += it["dir"] * 4
        rect = rect_atual(it["plat"]) or it["plat"]["rect"]
        esq, _, dir_, _ = recortar(rect)
        centro = it["x"] + it["w"] / 2
        if centro < esq or centro > dir_:  # passou da borda: comeca a cair
            pes = it["y"] + it["h"] * 0.8
            candidatos = []
            for p in listar_janelas() + [chao()]:
                e2, t2, d2, _ = recortar(p["rect"])
                if e2 <= centro <= d2 and t2 > pes + 2:
                    candidatos.append((t2, p))
            it["pouso"] = min(candidatos, key=lambda c: c[0])[1] if candidatos else chao()
            it["estado"] = "caindo"
    elif it["estado"] == "caindo":
        it["vy"] = min(it["vy"] + GRAVIDADE, QUEDA_MAX)
        it["y"] += it["vy"]
        p = it["pouso"]
        esq, topo, dir_, _ = recortar(rect_atual(p) or p["rect"])
        if it["y"] + it["h"] * 0.8 >= topo:  # chegou la embaixo
            it["y"] = topo - it["h"] + it["h"] * 0.2
            it["plat"] = p
            it["frac"] = min(1.0, max(0.0, (it["x"] - esq) / max(1, dir_ - esq - it["w"])))
            it["estado"] = None


# ---------------- pontinho vermelho (laser) ----------------
def iniciar_laser():
    if est["laser"] or est["modo"] in ("segurado", "caindo", "dentro", "entrando"):
        return
    win = tk.Toplevel(root)
    win.overrideredirect(True)
    win.attributes("-topmost", True)
    win.attributes("-transparentcolor", CHAVE)
    win.configure(bg=CHAVE)
    img = ImageTk.PhotoImage(desenhar_ponto())
    tk.Label(win, image=img, bg=CHAVE, bd=0).pack()
    win.image = img  # guarda a imagem pra ela nao sumir
    sem_foco(win, atravessar=True)  # os cliques atravessam o pontinho
    est["laser"] = {"win": win, "fim": time.time() + LASER_SEGUNDOS, "prox_plat": 0.0}
    est["item"], est["entrar"], est["alarme"], est["curioso"] = None, None, False, False
    est["turbo"], est["zoom_n"] = 2.0, 0
    falar(random.choice(FALAS_LASER), 2.0)
    tocar_som("laser")
    log("pontinho vermelho ligado")


def laser_tick(agora):
    L = est["laser"]
    if not L:
        return
    if agora > L["fim"] or est["modo"] in ("segurado", "caindo", "dentro", "entrando"):
        fim_laser()
        return
    mx, my = root.winfo_pointerxy()
    L["win"].geometry(f"+{int(mx - 12)}+{int(my - 12)}")
    if est["plat"] is None:
        est["plat"] = chao()
    if agora > L["prox_plat"]:  # de vez em quando procura o lugar logo embaixo do pontinho
        L["prox_plat"] = agora + 0.4
        candidatos = []
        for p in listar_janelas() + [chao()]:
            esq, topo, dir_, _ = recortar(p["rect"])
            if esq <= mx <= dir_ and topo >= my - 20:
                candidatos.append((topo, p))
        if candidatos:
            p = min(candidatos, key=lambda c: c[0])[1]
            if not mesma(p, est["plat"]):
                est["plat"] = p
                ajustar_tamanho(p)
    esq, _, dir_, _ = recortar(rect_atual(est["plat"]) or est["plat"]["rect"])
    larg = largura_gato()
    est["frac"] = min(1.0, max(0.0, (mx - larg / 2 - esq) / max(1, dir_ - esq - larg)))
    est["modo"] = "andando"


def fim_laser():
    L = est["laser"]
    est["laser"] = None
    est["turbo"] = 1.0
    if L:
        L["win"].destroy()
    log("pontinho vermelho desligado")
    if est["modo"] == "andando":
        falar(random.choice(FALAS_LASER_FIM), 3.0)
        sentar()


# ---------------- loop principal ----------------
def verificar_mudanca(agora):
    """Janela abriu ou fechou na tela principal? O gato muda de lugar, mas so depois de
    ter ficado pelo menos MIN_ESTADIA segundos onde esta."""
    if agora < sig["prox"]:
        return
    sig["prox"] = agora + 1
    ids = frozenset(j["hwnd"] for j in listar_janelas())
    antes, sig["ids"] = sig["ids"], ids
    if antes is not None and ids != antes:
        sig["pendente"] = True
        sig["novas"] |= set(ids - antes)  # as janelas que acabaram de abrir
        log("janela abriu ou fechou na tela principal")
    if not sig["pendente"] or est["item"] is not None or est["modo"] in ("comendo", "levantando", "segurado", "caindo", "entrando", "dentro",
                                                                   "empurrando") or anel["aberto"] or est["laser"] or est["zoom_n"] > 0:
        return
    descansando = est["modo"] in ("sentando", "dormindo", "extra") and agora - est["desde"] < MIN_ESTADIA
    if not descansando:
        acordar("janela abriu ou fechou")


def passo_interno():
    agora = time.time()
    for it in itens:
        posicionar_item(it)
    anel_tick(agora)
    carinho_tick(agora)
    alarme_tick(agora)
    laser_tick(agora)
    verificar_mudanca(agora)

    # balao de fala: some depois do tempo e acompanha o gato enquanto aparece
    if est["fala_ate"] and agora > est["fala_ate"]:
        balao.withdraw()
        est["fala_ate"] = 0.0
    elif est["fala_ate"]:
        posicionar_balao()
    if (FALA_ALEATORIA and agora > est["proxima_fala"]
            and est["modo"] in ("dormindo", "sentando", "extra")):
        falar(random.choice(FALAS_SONO))
        tocar_som("fala")
        est["proxima_fala"] = agora + random.uniform(*FALA_ALEATORIA)

    modo = est["modo"]
    if modo == "dentro":  # escondido na pasta: so fica de olho se alguem abriu ela
        pasta_tick(agora)
        return
    if modo == "segurado":  # no colo: a posicao vem do mouse (veja arrastar)
        set_quadro(4, 0)
        root.geometry(f"+{int(est['x'])}+{int(est['y'])}")
        return
    if anel["aberto"] and modo == "andando":  # com o anel aberto o gato espera quietinho
        set_quadro(4, 2)
        root.geometry(f"+{int(est['x'])}+{int(est['y'])}")
        return
    if modo == "parado":
        set_quadro(4, 2)
        if agora > est["acorda"]:
            escolher()
        return

    if est["item"] is not None and modo == "andando":
        est["plat"] = est["item"]["plat"]  # o item pode ter mudado de lugar
        est["frac"] = est["item"]["frac"]
    rect = rect_atual(est["plat"])
    if rect is None:  # a janela fechou, minimizou ou saiu da tela principal
        log("o lugar sumiu, procurando outro")
        escolher()
    else:
        tx, ty = alvo_xy(rect)
        vel = VELOCIDADE * est["escala"] / 2
        if est["carinho"] and modo in ("dormindo", "sentando", "extra"):
            seguir(tx, ty, vel)
            set_quadro(4, 3)  # sentadinho de olhos fechados, felizao
        elif modo == "andando":
            vx = vel * est["turbo"]  # correndo (corrida louca ou pontinho) = mais rapido
            dx, dy = tx - est["x"], ty - est["y"]
            de_lado = abs(dx) > vx
            if de_lado:
                est["x"] += vx if dx > 0 else -vx
            else:
                est["x"] = tx
            # sobe/desce devagar: comeca e termina de leve e nunca passa da velocidade de andar
            passo_y = min(abs(dy), max(1.0, min(vx, abs(dy) * 0.1)))
            est["y"] += passo_y if dy > 0 else -passo_y
            if de_lado:
                linha = 1 if dx > 0 else 3      # direita / esquerda
            else:
                linha = 0 if dy > 0 else 2      # descendo (de frente) / subindo (de costas)
            chegou = not de_lado and abs(ty - est["y"]) < 3
            if est["laser"] and chegou:
                set_quadro(4, 2)  # sentadinho, esperando o pontinho se mexer
            else:
                set_quadro(linha, int(agora * 8 * (2 if est["turbo"] > 1 else 1)) % 4)
            if chegou and not est["laser"]:
                if est["item"] is not None:
                    chegar_no_item()
                elif est["zoom_n"] > 0:
                    proxima_perna()
                elif est["entrar"]:
                    entrar_na_pasta()
                else:
                    sentar()
        elif modo == "caindo":
            est["x"] += max(-vel, min(vel, tx - est["x"]))  # ajuste leve de lado
            if est["y"] < ty:  # caindo: acelera com a gravidade
                est["vy"] = min(est["vy"] + GRAVIDADE, QUEDA_MAX)
                est["y"] = min(ty, est["y"] + est["vy"])
            else:              # o lugar esta um pouquinho acima: sobe de leve
                est["y"] = max(ty, est["y"] - vel)
            set_quadro(0, 0)
            if abs(est["y"] - ty) < 0.5 and abs(est["x"] - tx) < 1:
                est["vy"] = 0.0
                log("aterrissou")
                falar(random.choice(FALAS_POUSO), 2.0)
                if est["entrar"]:
                    entrar_na_pasta()  # caiu em cima de uma das PASTAS
                else:
                    depois_de_comer()  # vai atras de um item, se tiver; senao senta e dorme
        elif modo == "empurrando":  # dando patadas no item na borda da janela
            seguir(tx, ty, vel)
            it = est["item"]
            dt = agora - est["acao_ini"]
            set_quadro(5, int(dt * 6) % 4)  # patinha
            if it is None:
                escolher()
            elif not it["empurrou"] and dt > 1.0:
                iniciar_deslize(it)  # patada!
                falar(random.choice(FALAS_DERRUBAR), 2.5)
                tocar_som("derrubar")
            elif it["empurrou"] and it.get("estado") is None:  # o item ja pousou la embaixo
                ir_ate_item(it)
        elif modo == "entrando":
            seguir(tx, ty, vel)
            set_quadro(4, 2)
            if agora > est["acorda"]:
                esconder()
        elif modo == "sentando":
            seguir(tx, ty, vel)
            set_quadro(4, 2)
            if agora > est["acorda"]:
                dormir()
                if est["curioso"]:  # chegou numa janela nova: da uma espiada antes de dormir
                    est["curioso"] = False
                    iniciar_extra("olhar")
                    falar(random.choice(FALAS_CURIOSO), 3.0)
        elif modo == "levantando":
            seguir(tx, ty, vel)
            set_quadro(4, 2)
            if agora > est["acorda"]:
                escolher()
        elif modo == "comendo":
            seguir(tx, ty, vel)
            set_quadro(5, int(agora * 4) % 4)  # lambendo a pata
            if agora > est["acorda"]:
                depois_de_comer()
        elif modo == "extra":  # uma gracinha no meio do sono
            seguir(tx, ty, vel)
            dt = agora - est["acao_ini"]
            if est["acao"] == "lamber":
                set_quadro(5, int(dt * 4) % 4)
            elif est["acao"] == "esticar":
                set_quadro(6, min(3, int(dt / 0.35)))  # vai deitando aos poucos
            else:  # olhar em volta
                set_quadro(4, 1 + int(dt * 1.5) % 3)
            if agora > est["acorda"]:
                acordar("acabou o sono")
            elif agora > est["acao_fim"]:
                est["modo"] = "dormindo"
                agendar_extra()
        else:  # dormindo: acompanha o lugar, de leve, se ele mexer
            seguir(tx, ty, vel)
            zs = 1 + int(agora * 1.5) % 3
            if est["pose"] == "bolinha":
                set_quadro(7, int(agora * 1.4) % 2, zs)
            else:
                set_quadro(6, 2 + int(agora * 0.8) % 2, zs)
            if agora > est["acorda"]:
                acordar("acabou o sono")
            elif agora > est["proximo_extra"]:
                iniciar_extra()
    if est["modo"] != "dentro":  # escondido na pasta: nao traz o gato de volta pra tela
        root.geometry(f"+{int(est['x'] + est['tremer'])}+{int(est['y'])}")


def passo():
    try:
        passo_interno()
    except Exception:
        erro = traceback.format_exc()
        if erro != est.get("ultimo_erro"):  # mostra cada erro uma vez so, sem encher o CMD
            est["ultimo_erro"] = erro
            print(erro, flush=True)
    root.after(30, passo)


# ---------------- menu e cliques ----------------
menu = tk.Menu(root, tearoff=0)
for nome in ITENS:
    menu.add_command(label=f"Dar {nome}", command=lambda n=nome: dar_item(n))
menu.add_separator()
menu.add_command(label="Fechar o gato", command=root.destroy)


def abrir_menu(e):
    try:
        menu.tk_popup(e.x_root, e.y_root)
    finally:
        menu.grab_release()


def pegar(e):
    est["arrasto"] = {"dx": e.x_root - est["x"], "dy": e.y_root - est["y"],
                      "x0": e.x_root, "y0": e.y_root, "moveu": False}


def arrastar(e):
    a = est["arrasto"]
    if not a:
        return
    if not a["moveu"]:
        if abs(e.x_root - a["x0"]) + abs(e.y_root - a["y0"]) < 6:
            return  # ainda e so um clique tremido
        a["moveu"] = True
        est["modo"] = "segurado"
        est["item"] = None  # se tinha item na lista, ele vai atras depois de pousar
        log("pegaram o gato no colo")
        falar(random.choice(FALAS_PEGAR), 2.5)
        tocar_som("pegar")
    est["x"] = e.x_root - a["dx"]
    est["y"] = e.y_root - a["dy"]
    root.geometry(f"+{int(est['x'])}+{int(est['y'])}")


def largar(e):
    a, est["arrasto"] = est["arrasto"], None
    if a is None:
        return
    if a["moveu"]:
        soltar()
    else:
        tocar_som("clique")
        acordar("clique")


gato.bind("<ButtonPress-1>", pegar)
gato.bind("<B1-Motion>", arrastar)
gato.bind("<ButtonRelease-1>", largar)
gato.bind("<Motion>", acariciar)
gato.bind("<Button-3>", lambda e: abrir_anel())
gato.bind("<Shift-Button-3>", abrir_menu)  # o menu de texto antigo

log(f"Gato iniciado. Tela principal: {TELA_W}x{TELA_H}. Excecoes: {EXCECOES or 'nenhuma'}")
passo()
root.mainloop()

# DICA: pra rodar SEM o CMD aparecer, renomeie este arquivo de .py para .pyw e de dois
# cliques nele (ou rode com pythonw.exe). Nesse modo nao ha onde mostrar o log.