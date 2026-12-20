import win32gui
import win32ui
import win32con
import win32api
from PIL import Image

exe_path = r"S:\DCS World\bin\DCS.exe"

large, small = win32gui.ExtractIconEx(exe_path, 0, 1)
if not large:
    print("❌ Aucun icône trouvé.")
    exit()

hicon = large[0]
icon_w = icon_h = win32api.GetSystemMetrics(win32con.SM_CXICON)

hdc = win32ui.CreateDCFromHandle(win32gui.GetDC(0))
memdc = hdc.CreateCompatibleDC()
bmp = win32ui.CreateBitmap()
bmp.CreateCompatibleBitmap(hdc, icon_w, icon_h)
memdc.SelectObject(bmp)

win32gui.DrawIconEx(memdc.GetSafeHdc(), 0, 0, hicon, icon_w, icon_h, 0, None, win32con.DI_NORMAL)

bmpinfo = bmp.GetInfo()
bmpstr = bmp.GetBitmapBits(True)

image = Image.frombuffer(
    "RGB",
    (bmpinfo['bmWidth'], bmpinfo['bmHeight']),
    bmpstr, 'raw', 'BGRX', 0, 1)

image.save("dcs_icon.ico", format="ICO")
print("✅ Icône extraite avec succès : dcs_icon.ico")
