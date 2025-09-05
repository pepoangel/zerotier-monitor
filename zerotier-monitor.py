#!/usr/bin/env python3
"""
ZeroTier Monitor - Cliente Linux con Tkinter
Versión con cierre mejorado - NO se cuelga
"""

import tkinter as tk
from tkinter import ttk, messagebox
import requests
import threading
import time
import json
import os
import signal
import sys
from datetime import datetime

class ZeroTierAPI:
    """Cliente para la API de ZeroTier"""
    
    def __init__(self, api_token, network_id):
        self.api_token = api_token
        self.network_id = network_id
        self.base_url = "https://api.zerotier.com/api/v1"
        
    def get_network_members(self):
        """Obtener miembros de la red"""
        headers = {
            'Authorization': f'Bearer {self.api_token}',
            'Content-Type': 'application/json'
        }
        
        try:
            url = f"{self.base_url}/network/{self.network_id}/member"
            response = requests.get(url, headers=headers, timeout=8)
            response.raise_for_status()
            members = response.json()
            return members
        except Exception as e:
            raise Exception(f"Error API: {e}")
    
    def get_network_info(self):
        """Obtener información de la red"""
        headers = {
            'Authorization': f'Bearer {self.api_token}',
            'Content-Type': 'application/json'
        }
        
        try:
            url = f"{self.base_url}/network/{self.network_id}"
            response = requests.get(url, headers=headers, timeout=5)
            response.raise_for_status()
            return response.json()
        except:
            return None

def determine_online_status(member_data):
    """Función independiente para determinar si un host está online"""
    api_online = member_data.get('online', False)
    last_seen = member_data.get('lastSeen', 0)
    now = int(time.time() * 1000)
    seen_recently = (now - last_seen) < (3 * 60 * 1000) if last_seen > 0 else False
    
    last_online = member_data.get('lastOnline', 0)
    online_recently = (now - last_online) < (3 * 60 * 1000) if last_online > 0 else False
    
    return api_online or seen_recently or online_recently

class ConfigWindow:
    """Ventana de configuración"""
    
    def __init__(self, parent, current_token="", current_network=""):
        self.result = None
        self.testing = False
        
        self.window = tk.Toplevel(parent)
        self.window.title("⚙️ Configuración")
        self.window.geometry("450x300")
        self.window.resizable(False, False)
        self.window.transient(parent)
        self.window.grab_set()
        
        self.center_window()
        self.create_widgets(current_token, current_network)
        
    def center_window(self):
        """Centrar ventana"""
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f"{width}x{height}+{x}+{y}")
        
    def create_widgets(self, current_token, current_network):
        """Crear widgets"""
        main_frame = tk.Frame(self.window, bg='white', padx=15, pady=15)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Título
        title_label = tk.Label(main_frame, text="⚙️ Configuración ZeroTier", 
                              font=("Arial", 14, "bold"), bg='white')
        title_label.pack(pady=(0, 15))
        
        # API Token
        tk.Label(main_frame, text="🔑 API Token:", font=("Arial", 10, "bold"), 
                bg='white').pack(anchor=tk.W, pady=(0, 3))
        
        self.token_var = tk.StringVar(value=current_token)
        self.token_entry = tk.Entry(main_frame, textvariable=self.token_var, 
                                   font=("Courier", 9), show="*", width=50)
        self.token_entry.pack(fill=tk.X, pady=(0, 10))
        
        # Network ID
        tk.Label(main_frame, text="🌐 Network ID:", font=("Arial", 10, "bold"), 
                bg='white').pack(anchor=tk.W, pady=(0, 3))
        
        self.network_var = tk.StringVar(value=current_network)
        network_entry = tk.Entry(main_frame, textvariable=self.network_var, 
                                font=("Courier", 10), width=50)
        network_entry.pack(fill=tk.X, pady=(0, 15))
        
        # Instrucciones
        instructions = tk.Label(main_frame, 
                               text="1. Ve a https://my.zerotier.com/\n2. Account → API Access Tokens\n3. Generate New Token\n4. Copia el Network ID (16 caracteres)",
                               font=("Arial", 9), bg='white', fg='#666', justify=tk.LEFT)
        instructions.pack(pady=(0, 15))
        
        # Botones
        button_frame = tk.Frame(main_frame, bg='white')
        button_frame.pack(fill=tk.X)
        
        tk.Button(button_frame, text="❌ Cancelar", command=self.cancel, 
                 font=("Arial", 10)).pack(side=tk.LEFT, padx=(0, 10))
        
        self.save_btn = tk.Button(button_frame, text="✅ Probar y Guardar", 
                                 command=self.test_and_save, font=("Arial", 10, "bold"))
        self.save_btn.pack(side=tk.LEFT)
        
        self.token_entry.focus()
        
    def test_and_save(self):
        """Probar conexión"""
        if self.testing:
            return
            
        token = self.token_var.get().strip()
        network_id = self.network_var.get().strip()
        
        if len(token) < 20:
            messagebox.showerror("Error", "Token muy corto")
            return
            
        if len(network_id) != 16:
            messagebox.showerror("Error", "Network ID debe tener 16 caracteres")
            return
        
        self.testing = True
        self.save_btn.config(text="🔄 Probando...", state=tk.DISABLED)
        
        def test_connection():
            try:
                api = ZeroTierAPI(token, network_id)
                members = api.get_network_members()
                
                self.window.after(0, lambda: self.connection_success(token, network_id, len(members)))
            except Exception as e:
                self.window.after(0, lambda: self.connection_error(str(e)))
        
        threading.Thread(target=test_connection, daemon=True).start()
    
    def connection_success(self, token, network_id, member_count):
        """Conexión exitosa"""
        self.testing = False
        self.save_btn.config(text="✅ Probar y Guardar", state=tk.NORMAL)
        
        if messagebox.askyesno("Éxito", f"✅ ¡Conexión exitosa!\n\nHosts encontrados: {member_count}\n\n¿Guardar?"):
            self.result = (token, network_id)
            self.window.destroy()
    
    def connection_error(self, error_msg):
        """Error de conexión"""
        self.testing = False
        self.save_btn.config(text="✅ Probar y Guardar", state=tk.NORMAL)
        messagebox.showerror("Error", f"No se pudo conectar:\n\n{error_msg}")
    
    def cancel(self):
        """Cancelar"""
        self.window.destroy()

class HostCard(tk.Frame):
    """Tarjeta para un host"""
    
    def __init__(self, parent, member_data):
        super().__init__(parent, relief=tk.SOLID, borderwidth=1, padx=8, pady=6)
        
        # Datos
        self.name = member_data.get('name') or member_data.get('description') or "Sin nombre"
        self.ip_assignments = member_data.get('config', {}).get('ipAssignments', [])
        self.ip_address = self.ip_assignments[0] if self.ip_assignments else "Sin IP"
        self.authorized = member_data.get('config', {}).get('authorized', False)
        self.is_online = determine_online_status(member_data)
        
        # Colores
        if self.is_online:
            self.config(bg='#d5f4e6')
            text_color = '#155724'
        else:
            self.config(bg='#f8d7da')
            text_color = '#721c24'
        
        if parent is not None:
            self.create_widgets(text_color)
    
    def create_widgets(self, text_color):
        """Crear widgets"""
        main_frame = tk.Frame(self, bg=self.cget('bg'))
        main_frame.pack(fill=tk.X)
        
        # Status
        status_emoji = "🟢" if self.is_online else "🔴"
        tk.Label(main_frame, text=status_emoji, font=("Arial", 10), 
                bg=self.cget('bg')).pack(side=tk.LEFT, padx=(0, 5))
        
        # Nombre
        display_name = self.name[:15] + "..." if len(self.name) > 18 else self.name
        tk.Label(main_frame, text=display_name, font=("Arial", 10, "bold"), 
                bg=self.cget('bg'), fg=text_color, width=18, anchor='w').pack(side=tk.LEFT, padx=(0, 10))
        
        # IP
        tk.Label(main_frame, text=self.ip_address, font=("Courier", 9), 
                bg=self.cget('bg'), fg=text_color, width=15, anchor='w').pack(side=tk.LEFT, padx=(0, 10))
        
        # Autorización
        auth_emoji = "✅" if self.authorized else "❌"
        tk.Label(main_frame, text=auth_emoji, font=("Arial", 10), 
                bg=self.cget('bg')).pack(side=tk.RIGHT)

class ZeroTierMonitor:
    """Aplicación principal"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🌐 ZeroTier Monitor")
        self.root.geometry("500x400")
        self.root.minsize(400, 250)
        self.root.resizable(True, True)
        
        # Variables de control - IMPORTANTE
        self.running = False
        self.api = None
        self.update_thread = None
        self.config_file = os.path.join(os.path.expanduser("~"), "zerogui", "config.json")
        
        os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
        
        # Variables UI
        self.status_var = tk.StringVar(value="🔧 Sin configurar")
        self.network_var = tk.StringVar(value="Configura tu API")
        
        # Centrar ventana
        self.center_window()
        
        # Crear UI
        self.create_ui()
        
        # Cargar config
        self.load_config()
        
        # Manejar cierre - MUY IMPORTANTE
        self.root.protocol("WM_DELETE_WINDOW", self.safe_close)
    
    def center_window(self):
        """Centrar ventana"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_ui(self):
        """Crear interfaz"""
        # Frame principal
        main_frame = tk.Frame(self.root, bg='#f8f9fa', padx=8, pady=8)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Header
        header_frame = tk.Frame(main_frame, bg='#f8f9fa')
        header_frame.pack(fill=tk.X, pady=(0, 8))
        
        tk.Label(header_frame, text="🌐 ZeroTier Monitor", font=("Arial", 14, "bold"), 
                bg='#f8f9fa').pack(side=tk.LEFT)
        
        # Botones
        button_frame = tk.Frame(header_frame, bg='#f8f9fa')
        button_frame.pack(side=tk.RIGHT)
        
        tk.Button(button_frame, text="⚙️", width=3, command=self.show_config, 
                 font=("Arial", 10), cursor='hand2').pack(side=tk.LEFT, padx=(0, 3))
        
        tk.Button(button_frame, text="🔄", width=3, command=self.manual_refresh, 
                 font=("Arial", 10), cursor='hand2').pack(side=tk.LEFT, padx=(0, 3))
        
        tk.Button(button_frame, text="❌", width=3, command=self.safe_close, 
                 font=("Arial", 10), cursor='hand2').pack(side=tk.LEFT)
        
        # Info
        tk.Label(main_frame, textvariable=self.network_var, font=("Arial", 8), 
                bg='#f8f9fa', fg='#666').pack(fill=tk.X)
        
        tk.Label(main_frame, textvariable=self.status_var, font=("Arial", 9, "bold"), 
                bg='#f8f9fa').pack(fill=tk.X, pady=(2, 8))
        
        # Separador
        tk.Frame(main_frame, height=1, bg='#dee2e6').pack(fill=tk.X, pady=(0, 8))
        
        # Scroll frame
        self.create_scroll_frame(main_frame)
    
    def create_scroll_frame(self, parent):
        """Crear área scrollable"""
        canvas_frame = tk.Frame(parent, bg='#f8f9fa')
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        self.canvas = tk.Canvas(canvas_frame, bg='white', highlightthickness=0, bd=0)
        scrollbar = tk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview, width=12)
        
        self.hosts_frame = tk.Frame(self.canvas, bg='white')
        
        self.canvas.configure(yscrollcommand=scrollbar.set)
        canvas_window = self.canvas.create_window((0, 0), window=self.hosts_frame, anchor="nw")
        
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        def configure_scroll_region(event):
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        
        def configure_canvas_window(event):
            self.canvas.itemconfig(canvas_window, width=self.canvas.winfo_width())
        
        self.hosts_frame.bind("<Configure>", configure_scroll_region)
        self.canvas.bind("<Configure>", configure_canvas_window)
    
    def show_config(self):
        """Mostrar configuración"""
        current_token = ""
        current_network = ""
        
        if self.api:
            current_token = self.api.api_token
            current_network = self.api.network_id
        
        config_window = ConfigWindow(self.root, current_token, current_network)
        self.root.wait_window(config_window.window)
        
        if config_window.result:
            token, network_id = config_window.result
            self.save_config(token, network_id)
    
    def save_config(self, token, network_id):
        """Guardar configuración"""
        config = {
            'api_token': token,
            'network_id': network_id,
            'saved_at': datetime.now().isoformat()
        }
        
        try:
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            messagebox.showerror("Error", f"Error guardando: {e}")
            return
        
        self.api = ZeroTierAPI(token, network_id)
        self.network_var.set(f"ID: {network_id[:8]}...")
        self.status_var.set("✅ Configurado - Iniciando...")
        
        self.start_monitoring()
        self.update_hosts()
    
    def load_config(self):
        """Cargar configuración"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    token = config.get('api_token')
                    network_id = config.get('network_id')
                    
                    if token and network_id:
                        self.save_config(token, network_id)
        except Exception as e:
            print(f"Error cargando config: {e}")
    
    def start_monitoring(self):
        """Iniciar monitoreo"""
        # Parar hilo anterior si existe
        if self.running:
            self.running = False
            if self.update_thread and self.update_thread.is_alive():
                self.update_thread.join(timeout=1)
        
        self.running = True
        self.update_thread = threading.Thread(target=self.monitoring_loop, daemon=True)
        self.update_thread.start()
    
    def monitoring_loop(self):
        """Loop de monitoreo"""
        while self.running:
            if self.api and self.running:
                try:
                    self.update_hosts()
                except:
                    pass
            
            # Esperar 30 segundos, pero verificar cada segundo
            for _ in range(30):
                if not self.running:
                    break
                time.sleep(1)
    
    def update_hosts(self):
        """Actualizar hosts"""
        if not self.api or not self.running:
            return
        
        try:
            members = self.api.get_network_members()
            if self.running:
                self.root.after(0, lambda: self.update_ui(members))
        except:
            pass
    
    def update_ui(self, members):
        """Actualizar interfaz"""
        if not self.running:
            return
            
        try:
            # Limpiar
            for widget in self.hosts_frame.winfo_children():
                widget.destroy()
            
            if not members:
                self.status_var.set("❌ Sin hosts")
                return
            
            # Filtrar autorizados
            authorized = [m for m in members if m.get('config', {}).get('authorized', False)]
            
            if not authorized:
                self.status_var.set("⚠️ Sin autorización")
                return
            
            # Contar online
            online = sum(1 for member in authorized if determine_online_status(member))
            total = len(authorized)
            
            # Status
            status_emoji = "🟢" if online > 0 else "🔴"
            current_time = datetime.now().strftime('%H:%M')
            self.status_var.set(f"{status_emoji} {online}/{total} | {current_time}")
            
            # Ordenar
            authorized.sort(key=lambda x: (not determine_online_status(x), (x.get('name') or '').lower()))
            
            # Crear tarjetas
            for member in authorized:
                if not self.running:
                    break
                card = HostCard(self.hosts_frame, member)
                card.pack(fill=tk.X, pady=(0, 2))
        except:
            pass
    
    def manual_refresh(self):
        """Actualización manual"""
        if self.api:
            self.status_var.set("🔄 Actualizando...")
            threading.Thread(target=self.update_hosts, daemon=True).start()
        else:
            messagebox.showwarning("Advertencia", "Configura primero")
    
    def safe_close(self):
        """Cerrar de forma segura - CLAVE PARA NO COLGARSE"""
        print("🛑 Cerrando aplicación...")
        
        # Parar todo
        self.running = False
        
        # Esperar hilo
        if self.update_thread and self.update_thread.is_alive():
            try:
                self.update_thread.join(timeout=1)
            except:
                pass
        
        # Cerrar ventana
        try:
            self.root.quit()
            self.root.destroy()
        except:
            pass
        
        # Forzar salida
        try:
            sys.exit(0)
        except:
            os._exit(0)
    
    def run(self):
        """Ejecutar aplicación"""
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            self.safe_close()
        except:
            self.safe_close()

def main():
    """Función principal"""
    def signal_handler(signum, frame):
        print(f"\n🛑 Señal {signum} - Cerrando...")
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        app = ZeroTierMonitor()
        app.run()
    except:
        pass
    finally:
        sys.exit(0)

if __name__ == '__main__':
    main()