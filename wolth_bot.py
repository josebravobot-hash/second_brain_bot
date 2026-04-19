#!/usr/bin/env python3
import os
import json
import asyncio
import random
from datetime import datetime, timedelta
from gtts import gTTS
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
import time as time_module
import threading

# ========== CONFIGURACIÓN ==========
TOKEN = "8665804355:AAFiYYN5k5BuqXrFiFigFhXWwQX87VIJVl0"
DATA_FILE = "second_brain_data.json"
HORA_NOTIFICACION = "09:00"
# ===================================

# Lista de fotos de gatitos (URLs de imágenes reales)
FOTOS_GATITOS = [
    "https://cdn2.thecatapi.com/images/9j5.jpg",
    "https://cdn2.thecatapi.com/images/b8e.jpg",
    "https://cdn2.thecatapi.com/images/d4n.jpg",
    "https://cdn2.thecatapi.com/images/MTYwODgxMw.jpg",
    "https://cdn2.thecatapi.com/images/MTYwODg3Mw.jpg",
    "https://cdn2.thecatapi.com/images/MTYwODkwMw.jpg",
    "https://cdn2.thecatapi.com/images/MTYwODk3Mw.jpg",
    "https://cdn2.thecatapi.com/images/MTYwOTA0Mw.jpg",
    "https://cdn2.thecatapi.com/images/MTYwOTExMw.jpg",
    "https://cdn2.thecatapi.com/images/MTYwOTE4Mw.jpg",
]

def cargar_datos():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {"eventos": [], "tareas": [], "config": {"hora_notificacion": "09:00", "chat_id": None}}

def guardar_datos(datos):
    with open(DATA_FILE, "w") as f:
        json.dump(datos, f, indent=2)

def generar_audio(texto, archivo_salida="recordatorio.mp3"):
    try:
        tts = gTTS(text=texto, lang="es", slow=False)
        tts.save(archivo_salida)
        return archivo_salida
    except Exception as e:
        print(f"Error generando audio: {e}")
        return None

def obtener_tareas_con_fecha(dias=1):
    datos = cargar_datos()
    hoy = datetime.now().date()
    tareas_con_fecha = []
    tareas_sin_fecha = []
    
    for t in datos.get("tareas", []):
        if t.get("completada", False):
            continue
            
        fecha_limite = t.get("fecha_limite")
        if fecha_limite:
            try:
                dia, mes = map(int, fecha_limite.split("/"))
                año = hoy.year
                fecha_tarea = datetime(año, mes, dia).date()
                if fecha_tarea < hoy:
                    fecha_tarea = datetime(año + 1, mes, dia).date()
                dias_restantes = (fecha_tarea - hoy).days
                if dias_restantes <= dias:
                    tareas_con_fecha.append({
                        **t,
                        "dias_restantes": dias_restantes,
                        "fecha_obj": fecha_tarea
                    })
            except:
                tareas_sin_fecha.append(t)
        else:
            tareas_sin_fecha.append(t)
    
    tareas_con_fecha.sort(key=lambda x: x["dias_restantes"])
    return tareas_con_fecha, tareas_sin_fecha

async def enviar_recordatorio(context):
    datos = cargar_datos()
    chat_id = datos.get("config", {}).get("chat_id")
    
    if not chat_id:
        print("No hay chat_id guardado")
        return
    
    tareas_urgentes, tareas_normales = obtener_tareas_con_fecha(dias=1)
    todas_tareas = tareas_urgentes + tareas_normales
    
    # Elegir una foto de gatito aleatoria
    foto_gatito = random.choice(FOTOS_GATITOS)
    
    # ========== TEXTO ==========
    if not todas_tareas:
        mensaje_texto = "🌞 ¡Buenos días José! 🐱\n\nNo tienes tareas pendientes para hoy.\n\n¡Disfruta tu día y mima al gatito! 🎉\n\n🐾 *Un gatito para alegrarte el día* 🐾"
        mensaje_audio = "José, atención. No tienes tareas pendientes para hoy. ¡Disfruta tu día y mima al gatito!"
    else:
        if tareas_urgentes:
            tarea_principal = tareas_urgentes[0]["texto"]
        else:
            tarea_principal = tareas_normales[0]["texto"]
        
        numero_tareas = len(todas_tareas)
        
        mensaje_texto = f"🌞 *¡Buenos días José!* 🐱\n\n"
        mensaje_texto += f"📋 Tienes *{numero_tareas}* tareas pendientes.\n"
        mensaje_texto += f"⭐ La prioridad es: *{tarea_principal}*\n\n"
        
        if tareas_urgentes:
            mensaje_texto += "⚠️ *URGENTES (vence hoy):*\n"
            for i, t in enumerate(tareas_urgentes, 1):
                mensaje_texto += f"{i}. ❗ {t['texto']}\n"
            mensaje_texto += "\n"
        
        if tareas_normales:
            mensaje_texto += "📌 *Otras tareas:*\n"
            for i, t in enumerate(tareas_normales, 1):
                mensaje_texto += f"{i}. {t['texto']}\n"
        
        mensaje_texto += "\n💪 *¡Tú puedes!* Recuerda que tienes un gatito que alimentar. ¡A darle caña! 🐱\n\n"
        mensaje_texto += f"🐾 *Un gatito para darte energía* 🐾"
        
        mensaje_audio = f"José, atención. Tienes {numero_tareas} tareas pendientes. La prioridad es: {tarea_principal}. ¡Tú puedes! Tienes un Gatito que alimentar, ¡joder!"
    
    # Enviar texto
    try:
        await context.bot.send_message(chat_id=chat_id, text=mensaje_texto, parse_mode="Markdown")
        print(f"✅ Texto enviado a las {datetime.now().strftime('%H:%M:%S')}")
    except Exception as e:
        print(f"❌ Error enviando texto: {e}")
    
    # Enviar audio
    try:
        archivo_audio = generar_audio(mensaje_audio, "recordatorio_temp.mp3")
        if archivo_audio and os.path.exists(archivo_audio):
            with open(archivo_audio, "rb") as audio:
                await context.bot.send_voice(chat_id=chat_id, voice=audio)
            os.remove(archivo_audio)
            print(f"✅ Audio enviado a las {datetime.now().strftime('%H:%M:%S')}")
    except Exception as e:
        print(f"❌ Error enviando audio: {e}")
    
    # Enviar FOTO DEL GATITO
    try:
        await context.bot.send_photo(chat_id=chat_id, photo=foto_gatito, caption="🐱 ¡Aquí tienes tu dosis de ternura para hoy! ¡A por todas! 💪")
        print(f"✅ Foto de gatito enviada a las {datetime.now().strftime('%H:%M:%S')}")
    except Exception as e:
        print(f"❌ Error enviando foto: {e}")

def programador_recordatorios(app, chat_id):
    while True:
        try:
            datos = cargar_datos()
            hora_str = datos.get("config", {}).get("hora_notificacion", HORA_NOTIFICACION)
            horas, minutos = map(int, hora_str.split(":"))
            
            ahora = datetime.now()
            hora_recordatorio = ahora.replace(hour=horas, minute=minutos, second=0, microsecond=0)
            
            if ahora >= hora_recordatorio:
                hora_recordatorio += timedelta(days=1)
            
            segundos_espera = (hora_recordatorio - ahora).total_seconds()
            time_module.sleep(segundos_espera)
            
            async def enviar():
                class MockContext:
                    bot = app.bot
                await enviar_recordatorio(MockContext())
            
            asyncio.run(enviar())
            
        except Exception as e:
            print(f"Error en programador: {e}")
            time_module.sleep(60)

# ========== COMANDOS ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    
    datos = cargar_datos()
    if "config" not in datos:
        datos["config"] = {}
    datos["config"]["chat_id"] = chat_id
    if "hora_notificacion" not in datos["config"]:
        datos["config"]["hora_notificacion"] = HORA_NOTIFICACION
    guardar_datos(datos)
    
    if not hasattr(context.application, "programador_activo"):
        context.application.programador_activo = True
        hilo = threading.Thread(target=programador_recordatorios, args=(context.application, chat_id), daemon=True)
        hilo.start()
    
    hora_actual = datos["config"].get("hora_notificacion", HORA_NOTIFICACION)
    
    mensaje = f"""🧠 Second Brain Bot - Tu segundo cerebro 🐱

✅ Configurado. Recibirás cada día a las {hora_actual}:
   📝 Texto + 🎤 Audio + 🐱 Foto de gatito

📝 COMANDOS:

📅 EVENTOS:
/repetir [texto] [DD/MM] [HH:MM] [días]
/repetir_mensual [texto] [día] [HH:MM]
/eventos - Ver todos
/eliminar_evento [número]

✅ TAREAS:
/tarea [texto] - Agregar tarea
/tarea [texto] [DD/MM] - Con fecha límite
/tareas - Ver todas
/completar [número]
/eliminar_tarea [número]

🔔 CONFIGURACIÓN:
/hora [HH:MM] - Cambiar hora
/probar - Enviar recordatorio de prueba
/estado - Ver configuración
/gatito - Enviar foto de gatito ahora mismo"""
    
    await update.message.reply_text(mensaje)

async def gatito(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando para enviar una foto de gatito cuando quieras"""
    foto = random.choice(FOTOS_GATITOS)
    await update.message.reply_photo(photo=foto, caption="🐱 ¡Toma tu dosis de ternura! ¡Sigue así, campeón! 💪")

async def tarea(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        if not context.args:
            raise ValueError("Escribe algo después de /tarea")
        
        texto_completo = " ".join(context.args)
        fecha_limite = None
        palabras = texto_completo.split()
        texto_limpio = []
        
        for palabra in palabras:
            if "/" in palabra and len(palabra) <= 5:
                partes = palabra.split("/")
                if len(partes) == 2 and partes[0].isdigit() and partes[1].isdigit():
                    fecha_limite = palabra
                    continue
            texto_limpio.append(palabra)
        
        texto = " ".join(texto_limpio)
        
        tarea_nueva = {
            "id": int(datetime.now().timestamp()),
            "texto": texto,
            "fecha_limite": fecha_limite,
            "completada": False,
            "creada": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        
        datos = cargar_datos()
        if "tareas" not in datos:
            datos["tareas"] = []
        datos["tareas"].append(tarea_nueva)
        guardar_datos(datos)
        
        respuesta = f"✅ Tarea agregada:\n{texto}"
        if fecha_limite:
            respuesta += f"\n📅 Fecha límite: {fecha_limite}"
        
        await update.message.reply_text(respuesta)
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}\nUsa: /tarea [texto] o /tarea [texto] DD/MM")

async def tareas_lista(update: Update, context: ContextTypes.DEFAULT_TYPE):
    datos = cargar_datos()
    tareas_pendientes = [t for t in datos.get("tareas", []) if not t.get("completada", False)]
    
    if not tareas_pendientes:
        await update.message.reply_text("✅ ¡No tienes tareas pendientes! 🎉")
        return
    
    urgentes = []
    normales = []
    hoy = datetime.now().date()
    
    for t in tareas_pendientes:
        if t.get("fecha_limite"):
            try:
                dia, mes = map(int, t["fecha_limite"].split("/"))
                fecha_tarea = datetime(hoy.year, mes, dia).date()
                if fecha_tarea < hoy:
                    fecha_tarea = datetime(hoy.year + 1, mes, dia).date()
                if fecha_tarea == hoy:
                    urgentes.append(t)
                else:
                    normales.append(t)
            except:
                normales.append(t)
        else:
            normales.append(t)
    
    mensaje = "📋 MIS TAREAS:\n\n"
    
    if urgentes:
        mensaje += "⚠️ URGENTES (vence hoy):\n"
        for i, t in enumerate(urgentes, 1):
            mensaje += f"{i}. ❗ {t['texto']} 📅 {t['fecha_limite']}\n"
        mensaje += "\n"
    
    if normales:
        mensaje += "📌 Pendientes:\n"
        for i, t in enumerate(normales, len(urgentes) + 1):
            fecha_texto = f" 📅 {t['fecha_limite']}" if t.get("fecha_limite") else ""
            mensaje += f"{i}. {t['texto']}{fecha_texto}\n"
    
    mensaje += "\nUsa /completar [número] o /eliminar_tarea [número]"
    await update.message.reply_text(mensaje)

async def completar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        if not context.args:
            raise ValueError("Indica el número de la tarea")
        
        num = int(context.args[0]) - 1
        datos = cargar_datos()
        tareas_pendientes = [t for t in datos.get("tareas", []) if not t.get("completada", False)]
        
        if 0 <= num < len(tareas_pendientes):
            tarea_completada = tareas_pendientes[num]
            for t in datos["tareas"]:
                if t["id"] == tarea_completada["id"]:
                    t["completada"] = True
                    break
            guardar_datos(datos)
            await update.message.reply_text(f"🎉 ¡Completaste! {tarea_completada['texto']}")
            
            if tarea_completada.get("fecha_limite"):
                await update.message.reply_text("¡Bien hecho! La cumpliste justo a tiempo. 💪")
        else:
            await update.message.reply_text("❌ Número inválido. Usa /tareas")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}\nUsa: /completar [número]")

async def eliminar_tarea(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        if not context.args:
            raise ValueError("Indica el número de la tarea")
        
        num = int(context.args[0]) - 1
        datos = cargar_datos()
        tareas_pendientes = [t for t in datos.get("tareas", []) if not t.get("completada", False)]
        
        if 0 <= num < len(tareas_pendientes):
            tarea_eliminar = tareas_pendientes[num]
            datos["tareas"] = [t for t in datos["tareas"] if t["id"] != tarea_eliminar["id"]]
            guardar_datos(datos)
            await update.message.reply_text(f"🗑 Tarea eliminada: {tarea_eliminar['texto']}")
        else:
            await update.message.reply_text("❌ Número inválido. Usa /tareas")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}\nUsa: /eliminar_tarea [número]")

async def configurar_hora(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        if not context.args:
            raise ValueError("Indica una hora en formato HH:MM")
        
        nueva_hora = context.args[0]
        horas, minutos = map(int, nueva_hora.split(":"))
        
        if not (0 <= horas <= 23 and 0 <= minutos <= 59):
            raise ValueError("Hora inválida")
        
        datos = cargar_datos()
        if "config" not in datos:
            datos["config"] = {}
        datos["config"]["hora_notificacion"] = nueva_hora
        guardar_datos(datos)
        
        await update.message.reply_text(f"✅ Hora cambiada a las {nueva_hora}\nRecibirás TEXTO + AUDIO + GATITO a esa hora.")
        await update.message.reply_text("⚠️ Reinicia el bot para aplicar el cambio: python3 wolth_bot.py")
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}\nFormato: /hora 09:30")

async def probar_recordatorio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔔 Enviando recordatorio de prueba...")
    
    datos = cargar_datos()
    if not datos.get("config", {}).get("chat_id"):
        datos["config"] = datos.get("config", {})
        datos["config"]["chat_id"] = update.effective_chat.id
        guardar_datos(datos)
    
    await enviar_recordatorio(context)
    await update.message.reply_text("✅ Prueba completada. ¿Recibiste texto, audio y gatito?")

async def estado(update: Update, context: ContextTypes.DEFAULT_TYPE):
    datos = cargar_datos()
    config = datos.get("config", {})
    tareas = [t for t in datos.get("tareas", []) if not t.get("completada", False)]
    
    hoy = datetime.now().date()
    urgentes = 0
    for t in tareas:
        if t.get("fecha_limite"):
            try:
                dia, mes = map(int, t["fecha_limite"].split("/"))
                fecha_tarea = datetime(hoy.year, mes, dia).date()
                if fecha_tarea < hoy:
                    fecha_tarea = datetime(hoy.year + 1, mes, dia).date()
                if fecha_tarea == hoy:
                    urgentes += 1
            except:
                pass
    
    mensaje = f"""📊 ESTADO DEL BOT

⏰ Hora notificación: {config.get('hora_notificacion', '09:00')}
📱 Chat ID: {config.get('chat_id', 'No configurado')}

✅ Tareas pendientes: {len(tareas)}
⚠️ Urgentes (vence hoy): {urgentes}
📅 Eventos guardados: {len(datos.get('eventos', []))}

🎤 Audio: Activado
📝 Texto: Activado
🐱 Gatito: Activado"""
    
    await update.message.reply_text(mensaje)

# ========== EVENTOS ==========
async def repetir(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        args = context.args
        if len(args) < 4:
            raise ValueError("Formato: /repetir texto DD/MM HH:MM días")
        
        texto = " ".join(args[:-3])
        fecha_str = args[-3]
        hora_str = args[-2]
        dias = int(args[-1])
        
        evento = {
            "tipo": "repetitivo",
            "texto": texto,
            "fecha": fecha_str,
            "hora": hora_str,
            "intervalo_dias": dias,
        }
        
        datos = cargar_datos()
        if "eventos" not in datos:
            datos["eventos"] = []
        datos["eventos"].append(evento)
        guardar_datos(datos)
        
        await update.message.reply_text(f"✔ Evento guardado:\n{texto}\n{fecha_str} {hora_str}\nCada {dias} días")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")

async def repetir_mensual(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        args = context.args
        if len(args) < 3:
            raise ValueError("Formato: /repetir_mensual texto día_numero HH:MM")
        
        texto = " ".join(args[:-2])
        dia_mes = int(args[-2])
        hora = args[-1]
        
        evento = {
            "tipo": "mensual",
            "texto": texto,
            "dia_mes": dia_mes,
            "hora": hora
        }
        
        datos = cargar_datos()
        if "eventos" not in datos:
            datos["eventos"] = []
        datos["eventos"].append(evento)
        guardar_datos(datos)
        
        await update.message.reply_text(f"✔ Evento mensual:\n{texto}\nDía {dia_mes} a las {hora}")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")

async def eventos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    datos = cargar_datos()
    eventos_lista = datos.get("eventos", [])
    
    if not eventos_lista:
        await update.message.reply_text("📭 No hay eventos guardados.")
        return
    
    mensaje = "📅 Eventos guardados:\n\n"
    for i, ev in enumerate(eventos_lista, 1):
        if ev["tipo"] == "repetitivo":
            mensaje += f"{i}. 🔁 {ev['texto']} - {ev['fecha']} {ev['hora']} (cada {ev['intervalo_dias']} días)\n"
        else:
            mensaje += f"{i}. 📆 {ev['texto']} - Día {ev['dia_mes']} a las {ev['hora']}\n"
    
    await update.message.reply_text(mensaje)

async def eliminar_evento(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        num = int(context.args[0]) - 1
        datos = cargar_datos()
        
        if 0 <= num < len(datos.get("eventos", [])):
            eliminado = datos["eventos"].pop(num)
            guardar_datos(datos)
            await update.message.reply_text(f"🗑 Evento eliminado: {eliminado['texto']}")
        else:
            await update.message.reply_text("❌ Número inválido. Usa /eventos")
    except:
        await update.message.reply_text("Usa: /eliminar_evento [número]")

def main():
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("gatito", gatito))  # NUEVO COMANDO
    
    app.add_handler(CommandHandler("tarea", tarea))
    app.add_handler(CommandHandler("tareas", tareas_lista))
    app.add_handler(CommandHandler("pendientes", tareas_lista))
    app.add_handler(CommandHandler("completar", completar))
    app.add_handler(CommandHandler("eliminar_tarea", eliminar_tarea))
    
    app.add_handler(CommandHandler("repetir", repetir))
    app.add_handler(CommandHandler("repetir_mensual", repetir_mensual))
    app.add_handler(CommandHandler("eventos", eventos))
    app.add_handler(CommandHandler("eliminar_evento", eliminar_evento))
    
    app.add_handler(CommandHandler("hora", configurar_hora))
    app.add_handler(CommandHandler("probar", probar_recordatorio))
    app.add_handler(CommandHandler("estado", estado))
    
    print("🧠 Second Brain Bot con TEXTO + AUDIO + GATITOS corriendo...")
    print(f"📅 Recordatorios programados a las {HORA_NOTIFICACION}")
    app.run_polling()

if __name__ == "__main__":
    main()
