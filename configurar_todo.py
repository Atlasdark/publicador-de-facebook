import os
import re
import shutil
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, simpledialog
from PIL import Image

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
MEDIA_DIR = os.path.join(BASE_DIR, "media")
LISTA_GRUPOS = os.path.join(DATA_DIR, "lista_grupos.txt")
SPINTAX_FILE = os.path.join(DATA_DIR, "spintax.txt")
NEGOCIO_FILE = os.path.join(DATA_DIR, "negocio.txt")
ICONO_FILE = os.path.join(DATA_DIR, "logo.ico")


def convertir_logo_a_ico(ruta_imagen, ruta_salida_ico):
    """Convierte cualquier JPG/PNG/WEBP en un icono .ico cuadrado multi-resolucion."""
    with Image.open(ruta_imagen) as img:
        img = img.convert("RGBA")
        img.thumbnail((256, 256), Image.Resampling.LANCZOS)
        lienzo = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        offset = ((256 - img.width) // 2, (256 - img.height) // 2)
        lienzo.paste(img, offset)
        lienzo.save(
            ruta_salida_ico,
            format="ICO",
            sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
        )


def crear_lanzador_y_acceso_directo(nombre_negocio, ruta_ico):
    """Crea el .bat con el nombre del negocio, borra el anterior y crea el acceso directo en el Escritorio."""
    nombre_limpio = re.sub(r'[\\/*?:"<>|]', "", nombre_negocio).strip()
    if not nombre_limpio:
        nombre_limpio = "Mi Negocio"

    nombre_bat = f"Publicar {nombre_limpio}.bat"
    ruta_bat = os.path.join(BASE_DIR, nombre_bat)

    # 1. Crear el nuevo archivo .bat dinámico
    contenido_bat = (
        f'@echo off\n'
        f'title Publicador - {nombre_limpio}\n'
        f'cd /d "%~dp0"\n'
        f'if exist "venv\\Scripts\\activate.bat" (\n'
        f'    call venv\\Scripts\\activate.bat\n'
        f')\n'
        f'python asistente.py\n'
        f'pause\n'
    )
    with open(ruta_bat, "w", encoding="utf-8") as f:
        f.write(contenido_bat)

    # 2. Eliminar cualquier otro "Publicar *.bat" anterior (ej. Publicar Power Gym.bat)
    for archivo in os.listdir(BASE_DIR):
        if archivo.startswith("Publicar ") and archivo.endswith(".bat") and archivo != nombre_bat:
            try:
                os.remove(os.path.join(BASE_DIR, archivo))
            except Exception:
                pass

    # 3. Detectar la ruta real del Escritorio en Windows (soporta OneDrive)
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
            capture_output=True, text=True, check=True
        )
        escritorio = res.stdout.strip()
    except Exception:
        escritorio = os.path.join(os.path.expanduser("~"), "Desktop")

    ruta_lnk = os.path.join(escritorio, f"Publicar {nombre_limpio}.lnk")

    # 4. Crear el acceso directo en el Escritorio con el icono personalizado
    icono_param = f'$s.IconLocation = "{ruta_ico},0"; ' if ruta_ico and os.path.exists(ruta_ico) else ""
    ps_script = (
        f'$ws = New-Object -ComObject WScript.Shell; '
        f'$s = $ws.CreateShortcut("{ruta_lnk}"); '
        f'$s.TargetPath = "{ruta_bat}"; '
        f'$s.WorkingDirectory = "{BASE_DIR}"; '
        f'{icono_param}'
        f'$s.Save()'
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True)
    return nombre_bat, ruta_lnk


def pedir_texto_grande(root, numero_promo):
    """Abre una ventana amplia multilinea para pegar la promocion completa."""
    ventana = tk.Toplevel(root)
    ventana.title(f"Promoción #{numero_promo}")
    ventana.geometry("620x420")
    ventana.attributes("-topmost", True)
    ventana.grab_set()

    ventana.update_idletasks()
    x = (ventana.winfo_screenwidth() // 2) - (620 // 2)
    y = (ventana.winfo_screenheight() // 2) - (420 // 2)
    ventana.geometry(f"620x420+{x}+{y}")

    tk.Label(
        ventana,
        text=f"Pega o escribe tu PROMOCIÓN #{numero_promo}:",
        font=("Segoe UI", 11, "bold")
    ).pack(anchor="w", padx=15, pady=(15, 2))

    tk.Label(
        ventana,
        text="Puedes usar varios renglones, emojis y {opcion1|opcion2} para spintax.",
        font=("Segoe UI", 9),
        fg="#555555"
    ).pack(anchor="w", padx=15, pady=(0, 8))

    caja_texto = scrolledtext.ScrolledText(
        ventana,
        wrap=tk.WORD,
        font=("Segoe UI", 10),
        height=14
    )
    caja_texto.pack(fill=tk.BOTH, expand=True, padx=15, pady=5)
    caja_texto.focus_set()

    resultado = {"texto": None}

    def guardar():
        contenido = caja_texto.get("1.0", tk.END).strip()
        if not contenido:
            messagebox.showwarning("Campo vacío", "Escribe o pega el texto de la promoción antes de continuar.", parent=ventana)
            return
        resultado["texto"] = contenido
        ventana.destroy()

    def cancelar():
        ventana.destroy()

    frame_botones = tk.Frame(ventana)
    frame_botones.pack(fill=tk.X, padx=15, pady=12)

    tk.Button(
        frame_botones,
        text="Cancelar / Terminar",
        command=cancelar,
        font=("Segoe UI", 10),
        width=18
    ).pack(side=tk.LEFT)

    tk.Button(
        frame_botones,
        text="Guardar y elegir imagen →",
        command=guardar,
        bg="#2E7D32",
        fg="white",
        font=("Segoe UI", 10, "bold"),
        width=24
    ).pack(side=tk.RIGHT)

    ventana.wait_window()
    return resultado["texto"]


def configurar():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(MEDIA_DIR, exist_ok=True)

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    # 0. PASO DE IDENTIDAD DEL NEGOCIO Y LOGO (MARCA BLANCA)
    if messagebox.askyesno("Paso Inicial: Tu Negocio", "¿Quieres configurar el nombre de tu negocio, su logo y el botón en el Escritorio?"):
        negocio_actual = ""
        if os.path.exists(NEGOCIO_FILE):
            with open(NEGOCIO_FILE, "r", encoding="utf-8") as f:
                negocio_actual = f.read().strip()

        nombre_negocio = simpledialog.askstring(
            "Nombre del Negocio",
            "Escribe el nombre de tu negocio o página:\n(Así se llamará tu botón en el Escritorio)",
            initialvalue=negocio_actual or "Mi Negocio",
            parent=root
        )

        if nombre_negocio and nombre_negocio.strip():
            nombre_negocio = nombre_negocio.strip()
            with open(NEGOCIO_FILE, "w", encoding="utf-8") as f:
                f.write(nombre_negocio)

            ruta_ico_final = ICONO_FILE if os.path.exists(ICONO_FILE) else None

            if messagebox.askyesno("Logo del Negocio", "¿Quieres seleccionar el logo de tu negocio (.jpg / .png) para el ícono del botón?"):
                ruta_logo = filedialog.askopenfilename(
                    title="Selecciona el logo de tu negocio",
                    filetypes=[("Imágenes", "*.jpg *.jpeg *.png *.webp")]
                )
                if ruta_logo:
                    try:
                        convertir_logo_a_ico(ruta_logo, ICONO_FILE)
                        ruta_ico_final = ICONO_FILE
                    except Exception as e:
                        messagebox.showerror("Error con el logo", f"No se pudo convertir el logo a .ico:\n{e}")

            try:
                nombre_bat, _ = crear_lanzador_y_acceso_directo(nombre_negocio, ruta_ico_final)
                messagebox.showinfo(
                    "Botón Creado",
                    f"¡Listo! Se creó el arrancador '{nombre_bat}' y su acceso directo con tu logo en el Escritorio."
                )
            except Exception as e:
                messagebox.showerror("Error al crear botón", f"No se pudo crear el acceso directo:\n{e}")

    # 1. PASO DE GRUPOS
    if messagebox.askyesno("Paso 1: Grupos de Facebook", "¿Quieres configurar o actualizar tu lista de grupos?"):
        messagebox.showinfo(
            "Bloc de Notas - Grupos",
            "Se abrirá el Bloc de notas.\n\nPega tus enlaces de grupos (uno por línea), guarda los cambios (Ctrl + G) y ciérralo para continuar."
        )
        if not os.path.exists(LISTA_GRUPOS):
            with open(LISTA_GRUPOS, "w", encoding="utf-8") as f:
                f.write("# Pega aqui tus grupos (un enlace por linea):\n")
        os.system(f'notepad "{LISTA_GRUPOS}"')

    # 2. PASO DE PROMOCIONES E IMÁGENES PASO A PASO
    if messagebox.askyesno("Paso 2: Promociones", "¿Quieres registrar tus promociones y sus imágenes una por una?"):
        reemplazar = messagebox.askyesno(
            "Modo de guardado",
            "¿Quieres BORRAR las promociones anteriores para empezar limpias?\n\n(Sí = Borrar anteriores / No = Agregar al final)"
        )
        modo = "w" if reemplazar else "a"

        contador = 1
        bloques_nuevos = []

        while True:
            texto = pedir_texto_grande(root, contador)
            if not texto:
                break

            archivos_media = [f for f in os.listdir(MEDIA_DIR) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp'))]
            nombre_imagen_final = ""

            if archivos_media:
                top = tk.Toplevel(root)
                top.title(f"Selecciona imagen para Promo #{contador}")
                top.geometry("450x340")
                top.attributes("-topmost", True)
                top.grab_set()

                top.update_idletasks()
                x = (top.winfo_screenwidth() // 2) - (450 // 2)
                y = (top.winfo_screenheight() // 2) - (340 // 2)
                top.geometry(f"450x340+{x}+{y}")

                tk.Label(top, text=f"Elige una imagen existente para la Promo #{contador}:", font=("Segoe UI", 10, "bold")).pack(pady=10)

                lb = tk.Listbox(top, font=("Segoe UI", 10), selectmode=tk.SINGLE)
                for am in archivos_media:
                    lb.insert(tk.END, am)
                lb.pack(fill=tk.BOTH, expand=True, padx=15, pady=5)

                seleccion = {"val": None}

                def usar_existente():
                    idx = lb.curselection()
                    if idx:
                        seleccion["val"] = lb.get(idx)
                        top.destroy()
                    else:
                        messagebox.showwarning("Aviso", "Selecciona primero una imagen de la lista.", parent=top)

                def subir_nueva():
                    seleccion["val"] = "SUBIR_NUEVA"
                    top.destroy()

                frame_botones_img = tk.Frame(top)
                frame_botones_img.pack(fill=tk.X, padx=15, pady=12)

                tk.Button(
                    frame_botones_img,
                    text="📁 Subir nueva de PC",
                    command=subir_nueva,
                    bg="#1976D2",
                    fg="white",
                    font=("Segoe UI", 9, "bold")
                ).pack(side=tk.LEFT)

                tk.Button(
                    frame_botones_img,
                    text="Usar esta imagen",
                    command=usar_existente,
                    bg="#2E7D32",
                    fg="white",
                    font=("Segoe UI", 9, "bold")
                ).pack(side=tk.RIGHT)

                top.wait_window()
                nombre_imagen_final = seleccion["val"]

            if not nombre_imagen_final or nombre_imagen_final == "SUBIR_NUEVA":
                messagebox.showinfo(
                    f"Subir Imagen Nueva - Promo #{contador}",
                    f"Selecciona en tu computadora la imagen que irá ligada a la PROMOCIÓN #{contador}."
                )
                ruta_img = filedialog.askopenfilename(
                    title=f"Elige la imagen para la Promoción #{contador}",
                    filetypes=[("Imágenes", "*.jpg *.jpeg *.png *.webp")]
                )
                if ruta_img:
                    nombre_destino = f"promo_{contador}_{os.path.basename(ruta_img).replace(' ', '_')}"
                    ruta_destino = os.path.join(MEDIA_DIR, nombre_destino)
                    shutil.copy2(ruta_img, ruta_destino)
                    nombre_imagen_final = nombre_destino

            linea_imagen = f"\n@imagen: {nombre_imagen_final}" if nombre_imagen_final else ""
            bloque = f"===\n{texto}\n{linea_imagen.lstrip()}\n===\n" if linea_imagen else f"===\n{texto}\n===\n"
            bloques_nuevos.append(bloque)

            if not messagebox.askyesno("Continuar", f"¡Promoción #{contador} guardada con éxito!\n\n¿Quieres registrar la PROMOCIÓN #{contador + 1}?"):
                break
            contador += 1

        if bloques_nuevos:
            with open(SPINTAX_FILE, modo, encoding="utf-8") as f:
                f.writelines(bloques_nuevos)

    messagebox.showinfo("Completado", "¡Tu negocio, grupos y promociones han quedado perfectamente guardados!")


if __name__ == "__main__":
    configurar()
