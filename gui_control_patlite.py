import tkinter as tk
from tkinter import ttk, messagebox
import threading
import hid
from dataclasses import dataclass
from typing import List, Tuple

# ==================== Device Definitions ====================
VENDOR_ID = 0x191A
DEVICE_ID = 0x8003  # Updated to match C# code

# Command IDs
COMMAND_VERSION = 0x00
COMMAND_ID_CONTROL = 0x00
COMMAND_ID_SETTING = 0x01
COMMAND_ID_GETSTATE = 0x80

# LED Colors
LED_COLORS = {
    "Off": 0,
    "Red": 1,
    "Green": 2,
    "Yellow": 3,
    "Blue": 4,
    "Purple": 5,
    "Sky Blue": 6,
    "White": 7,
    "Keep Current": 15,
}

# LED Patterns
LED_PATTERNS = {
    "Off": 0,
    "Lit": 1,
    "Pattern 1": 2,
    "Pattern 2": 3,
    "Pattern 3": 4,
    "Pattern 4": 5,
    "Pattern 5": 6,
    "Pattern 6": 7,
    "Keep Current": 15,
}

# Buzzer Patterns
BUZZER_PATTERNS = {
    "Stop": 0,
    "Continuous": 1,
    "Sweep": 2,
    "Intermittent": 3,
    "Weak Caution": 4,
    "Strong Caution": 5,
    "Shining Star": 6,
    "London Bridge": 7,
    "Keep Current": 15,
}

# Buzzer Counts
BUZZER_COUNTS = {
    "Continuous": 0,
    "1 time": 1,
    "2 times": 2,
    "3 times": 3,
    "4 times": 4,
    "5 times": 5,
    "6 times": 6,
    "7 times": 7,
    "8 times": 8,
    "9 times": 9,
    "10 times": 10,
    "11 times": 11,
    "12 times": 12,
    "13 times": 13,
    "14 times": 14,
    "Keep Current": 15,
}

# Buzzer Volumes
BUZZER_VOLUMES = {
    "Mute": 0,
    "Volume 1": 1,
    "Volume 2": 2,
    "Volume 3": 3,
    "Volume 4": 4,
    "Volume 5": 5,
    "Volume 6": 6,
    "Volume 7": 7,
    "Volume 8": 8,
    "Volume 9": 9,
    "Maximum": 10,
    "Keep Current": 15,
}

# Settings
CONNECTION_SETTINGS = {
    "OFF": 0,
    "ON": 1,
}

SEND_BUFFER_SIZE = 8
BLANK = 0x00
BUZZER_COUNT_KEEP = 0x0F
BUZZER_KEEP = 0x0F
BUZZER_VOLUME_KEEP = 0x0F
LED_COLOR_KEEP = 0x0F
LED_PATTERN_KEEP = 0x0F


# ==================== Device Control Class ====================
class PatliteController:
    def __init__(self):
        self.device = None
        self.is_connected = False

    def check_and_connect(self) -> bool:
        """Auto-detect and connect to Patlite device if available"""
        try:
            # List all HID devices
            devices = hid.enumerate(VENDOR_ID, DEVICE_ID)
            
            # Debug: Print all available HID devices
            if not devices:
                all_devices = hid.enumerate()
                print(f"[DEBUG] No Patlite device found. Total HID devices: {len(all_devices)}")
                for i, dev in enumerate(all_devices):
                    print(f"  Device {i}: VID=0x{dev.get('vendor_id', 0):04X} PID=0x{dev.get('product_id', 0):04X} Path={dev.get('path', 'N/A')}")
                
                if self.device:
                    try:
                        self.device.close()
                    except:
                        pass
                self.device = None
                self.is_connected = False
                return False
            
            print(f"[DEBUG] Patlite device found! Devices: {len(devices)}")
            for i, dev in enumerate(devices):
                print(f"  Device {i}: Path={dev.get('path', 'N/A')} Serial={dev.get('serial_number', 'N/A')}")
            
            # If already connected, return True
            if self.is_connected and self.device:
                return True
            
            # Connect to the first device found
            self.device = hid.device()
            self.device.open(VENDOR_ID, DEVICE_ID)
            self.is_connected = True
            print("[DEBUG] Successfully connected to Patlite device")
            return True
        except Exception as e:
            print(f"[DEBUG] Auto-connect error: {e}")
            self.is_connected = False
            return False

    def disconnect(self):
        """Disconnect from device"""
        if self.device:
            try:
                self.device.close()
            except:
                pass
        self.is_connected = False

    def send_command(self, command_data: List[int]) -> bool:
        """Send command to device - auto-connect first"""
        # Try to connect if not already connected
        if not self.check_and_connect():
            return False
        
        try:
            # Prepare buffer with report ID
            buffer = [0x00] + command_data
            self.device.write(buffer)
            return True
        except Exception as e:
            print(f"Send error: {e}")
            self.is_connected = False
            return False

    def set_light(self, red: int, yellow: int, green: int) -> Tuple[bool, List[int]]:
        """Control LED - 3-color device"""
        command = [
            COMMAND_VERSION,        # [0] 0x00
            COMMAND_ID_CONTROL,     # [1] 0x00
            0xF0,                   # [2] Keep buzzer
            0x00,                   # [3] Buzzer pitch  
            (red << 4) | yellow,    # [4] Red (high) + Yellow (low)
            green << 4,             # [5] Green (high)
            0x00,                   # [6] No white
            0x00,                   # [7] Reserved
        ]
        success = self.send_command(command)
        return success, command

    def set_buzzer(self, buz_state: int, limit: int) -> Tuple[bool, List[int]]:
        """Control buzzer - matching VBA SetBuz function"""
        # BUZZER_PITCH defaults from VBA
        BUZZER_PITCH_DFLT_A = 0xE  # D7
        BUZZER_PITCH_DFLT_B = 0xF  # Stop
        
        command = [
            COMMAND_VERSION,                                    # [0] 0x00
            COMMAND_ID_CONTROL,                                # [1] 0x00
            (limit << 4) | buz_state,                          # [2] Limit (high) + Pattern (low)
            (BUZZER_PITCH_DFLT_A << 4) | BUZZER_PITCH_DFLT_B, # [3] Pitch A (high) + Pitch B (low)
            (0xF << 4) | 0xF,                                  # [4] LED RY keep
            (0xF << 4) | 0xF,                                  # [5] LED GB keep
            0xF << 4,                                          # [6] LED W keep
            0x00,                                              # [7] Reserved
        ]
        success = self.send_command(command)
        return success, command

    def set_volume(self, volume: int) -> Tuple[bool, List[int]]:
        """Set buzzer volume"""
        command = [
            COMMAND_VERSION,
            COMMAND_ID_CONTROL,
            (BUZZER_COUNT_KEEP << 4) | BUZZER_KEEP,
            volume,
            (LED_COLOR_KEEP << 4) | LED_PATTERN_KEEP,
            BLANK,
            BLANK,
            BLANK,
        ]
        success = self.send_command(command)
        return success, command

    def set_buzzer_full(self, pattern: int, count: int, volume: int) -> Tuple[bool, List[int]]:
        """Control buzzer pattern, count, and volume"""
        command = [
            COMMAND_VERSION,
            COMMAND_ID_CONTROL,
            (count << 4) | pattern,
            volume,
            (LED_COLOR_KEEP << 4) | LED_PATTERN_KEEP,
            BLANK,
            BLANK,
            BLANK,
        ]
        success = self.send_command(command)
        return success, command

    def reset(self) -> Tuple[bool, List[int]]:
        """Turn off LED and stop buzzer - matching VBA Reset function"""
        BUZZER_PITCH_OFF = 0x0
        
        command = [
            COMMAND_VERSION,        # [0] 0x00
            COMMAND_ID_CONTROL,     # [1] 0x00
            0x00,                   # [2] BUZZER_OFF
            BUZZER_PITCH_OFF,       # [3] Pitch OFF
            0x00,                   # [4] LED OFF (Red + Yellow)
            0x00,                   # [5] LED OFF (Green + Blue)
            0x00,                   # [6] LED OFF (White)
            0x00,                   # [7] Reserved
        ]
        success = self.send_command(command)
        return success, command

    def set_light_and_buzzer(self, red: int, yellow: int, green: int,
                            buzz_pattern: int, buzz_count: int) -> Tuple[bool, List[int]]:
        """Control LED and Buzzer - 3-color device"""
        BUZZER_PITCH_DFLT_A = 0xE  # D7
        BUZZER_PITCH_DFLT_B = 0xF  # Stop
        
        command = [
            COMMAND_VERSION,                                    # [0] 0x00
            COMMAND_ID_CONTROL,                                # [1] 0x00
            (buzz_count << 4) | buzz_pattern,                  # [2] Count (high) + Pattern (low)
            (BUZZER_PITCH_DFLT_A << 4) | BUZZER_PITCH_DFLT_B, # [3] Pitch A (high) + Pitch B (low)
            (red << 4) | yellow,                               # [4] Red (high) + Yellow (low)
            green << 4,                                        # [5] Green (high)
            0x00,                                              # [6] No white
            0x00,                                              # [7] Reserved
        ]
        success = self.send_command(command)
        return success, command

    def set_connection_display(self, setting: int) -> Tuple[bool, List[int]]:
        """Set connection display"""
        command = [
            COMMAND_VERSION,
            COMMAND_ID_SETTING,
            setting,
            BLANK,
            BLANK,
            BLANK,
            BLANK,
            BLANK,
        ]
        success = self.send_command(command)
        return success, command


# ==================== GUI Application ====================
class PatliteGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Patlite LED & Buzzer Controller")
        self.root.geometry("900x750")
        self.root.resizable(True, True)
        
        self.controller = PatliteController()
        self.last_command = None
        self.last_hex_format = ""
        
        self.setup_ui()
        self.check_connection()

    def setup_ui(self):
        """Setup the user interface"""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Connection Status Frame
        connection_frame = ttk.LabelFrame(main_frame, text="Device Status", padding="10")
        connection_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        self.status_label = ttk.Label(connection_frame, text="Waiting for device...", foreground="orange", font=("Arial", 12, "bold"))
        self.status_label.pack(side=tk.LEFT, padx=10)
        
        ttk.Button(connection_frame, text="Refresh", command=self.refresh_connection).pack(side=tk.LEFT, padx=5)
        
        # LED Control Frame
        led_frame = ttk.LabelFrame(main_frame, text="LED Control", padding="10")
        led_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)
        
        ttk.Label(led_frame, text="Color:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.led_color_var = tk.StringVar(value="Red")
        led_color_combo = ttk.Combobox(led_frame, textvariable=self.led_color_var, 
                                        values=["Red", "Yellow", "Green", "Off"], state="readonly", width=20)
        led_color_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(led_frame, text="Pattern:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.led_pattern_var = tk.StringVar(value="Lit")
        led_pattern_combo = ttk.Combobox(led_frame, textvariable=self.led_pattern_var,
                                          values=list(LED_PATTERNS.keys()), state="readonly", width=20)
        led_pattern_combo.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Button(led_frame, text="Apply LED", command=self.apply_led).grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        
        # Buzzer Control Frame
        buzzer_frame = ttk.LabelFrame(main_frame, text="Buzzer Control", padding="10")
        buzzer_frame.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)
        
        ttk.Label(buzzer_frame, text="Pattern:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.buzzer_pattern_var = tk.StringVar(value="Continuous")
        buzzer_pattern_combo = ttk.Combobox(buzzer_frame, textvariable=self.buzzer_pattern_var,
                                             values=list(BUZZER_PATTERNS.keys()), state="readonly", width=20)
        buzzer_pattern_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(buzzer_frame, text="Count:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.buzzer_count_var = tk.StringVar(value="Continuous")
        buzzer_count_combo = ttk.Combobox(buzzer_frame, textvariable=self.buzzer_count_var,
                                           values=list(BUZZER_COUNTS.keys()), state="readonly", width=20)
        buzzer_count_combo.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(buzzer_frame, text="Volume:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.buzzer_volume_var = tk.StringVar(value="Maximum")
        buzzer_volume_combo = ttk.Combobox(buzzer_frame, textvariable=self.buzzer_volume_var,
                                            values=list(BUZZER_VOLUMES.keys()), state="readonly", width=20)
        buzzer_volume_combo.grid(row=2, column=1, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Button(buzzer_frame, text="Apply Buzzer", command=self.apply_buzzer).grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        
        # Command Display Frame
        command_frame = ttk.LabelFrame(main_frame, text="Last Command Bytes (Copy Hex Format)", padding="10")
        command_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        # Scrollbar for command display
        scrollbar = ttk.Scrollbar(command_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.command_text = tk.Text(command_frame, height=10, width=80, yscrollcommand=scrollbar.set, 
                                     font=("Courier", 9), bg="lightgray")
        self.command_text.pack(side=tk.LEFT, fill=(tk.BOTH), expand=True)
        scrollbar.config(command=self.command_text.yview)
        
        # Copy button frame
        copy_frame = ttk.Frame(main_frame)
        copy_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        copy_btn = tk.Button(copy_frame, text="COPY HEX FORMAT", command=self.copy_hex_to_clipboard,
                            bg="#4CAF50", fg="white", font=("Arial", 10, "bold"), padx=10, pady=5)
        copy_btn.pack(side=tk.LEFT, padx=5)
        
        # Quick Actions Frame
        action_frame = ttk.LabelFrame(main_frame, text="Quick Actions & Scenarios", padding="10")
        action_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        # Row 1: Basic colors - use tk.Button for better colored buttons
        color_frame = ttk.Frame(action_frame)
        color_frame.pack(side=tk.LEFT, padx=5)
        ttk.Label(color_frame, text="Single Colors:").pack(side=tk.LEFT, padx=3)
        
        # Create colored buttons
        btn_red = tk.Button(color_frame, text="RED", command=self.quick_red, 
                           bg="#FF0000", fg="white", font=("Arial", 9, "bold"), width=8, padx=3, pady=3)
        btn_red.pack(side=tk.LEFT, padx=2)
        
        btn_green = tk.Button(color_frame, text="GREEN", command=self.quick_green,
                             bg="#00CC00", fg="white", font=("Arial", 9, "bold"), width=8, padx=3, pady=3)
        btn_green.pack(side=tk.LEFT, padx=2)
        
        btn_yellow = tk.Button(color_frame, text="YELLOW", command=self.quick_blue,
                            bg="#FFFF00", fg="black", font=("Arial", 9, "bold"), width=8, padx=3, pady=3)
        btn_yellow.pack(side=tk.LEFT, padx=2)
        
        btn_reset = tk.Button(color_frame, text="OFF", command=self.reset_device,
                             bg="#808080", fg="white", font=("Arial", 9, "bold"), width=8, padx=3, pady=3)
        btn_reset.pack(side=tk.LEFT, padx=2)
        
        # Row 2: Color combinations
        combo_frame = ttk.Frame(action_frame)
        combo_frame.pack(side=tk.LEFT, padx=5)
        ttk.Label(combo_frame, text="Combinations:").pack(side=tk.LEFT, padx=3)
        
        btn_ry = tk.Button(combo_frame, text="R+Y", command=self.quick_red_yellow,
                          bg="#FF8800", fg="white", font=("Arial", 9, "bold"), width=8, padx=3, pady=3)
        btn_ry.pack(side=tk.LEFT, padx=2)
        
        btn_yg = tk.Button(combo_frame, text="Y+G", command=self.quick_yellow_green,
                          bg="#88FF00", fg="black", font=("Arial", 9, "bold"), width=8, padx=3, pady=3)
        btn_yg.pack(side=tk.LEFT, padx=2)
        
        btn_rg = tk.Button(combo_frame, text="R+G", command=self.quick_red_green,
                          bg="#FF00CC", fg="white", font=("Arial", 9, "bold"), width=8, padx=3, pady=3)
        btn_rg.pack(side=tk.LEFT, padx=2)
        
        btn_all = tk.Button(combo_frame, text="ALL", command=self.quick_all,
                           bg="#FFFFFF", fg="black", font=("Arial", 9, "bold"), width=8, padx=3, pady=3)
        btn_all.pack(side=tk.LEFT, padx=2)
        
        # Row 2: Scenarios
        action_frame2 = ttk.Frame(main_frame)
        action_frame2.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        ttk.Label(action_frame2, text="Scenarios:").pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame2, text="Red + Alarm", command=self.scenario_red_alarm).pack(side=tk.LEFT, padx=3)
        ttk.Button(action_frame2, text="Green + Alarm", command=self.scenario_green_alarm).pack(side=tk.LEFT, padx=3)
        ttk.Button(action_frame2, text="Red + Beep", command=self.scenario_red_beep).pack(side=tk.LEFT, padx=3)
        ttk.Button(action_frame2, text="Green + Beep", command=self.scenario_green_beep).pack(side=tk.LEFT, padx=3)
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

    def display_command(self, command: List[int], description: str = ""):
        """Display command bytes in hex format like { 0x00, 0x01, ... }"""
        # Format as { 0x00, 0x01, ... }
        hex_format = "{ " + ", ".join([f"0x{b:02X}" for b in command]) + " }"
        
        content = f"Description: {description}\n\n"
        content += f"Hex Format (Copy này):\n{hex_format}\n\n"
        content += f"Alternative Formats:\n"
        content += f"  Decimal: {command}\n"
        content += f"  Binary: {' '.join([f'{b:08b}' for b in command])}\n\n"
        content += "Byte Structure (3-Color Device):\n"
        content += f"  [0] Version:        0x{command[0]:02X}\n"
        content += f"  [1] Command ID:     0x{command[1]:02X}\n"
        content += f"  [2] Buzzer Ctrl:    0x{command[2]:02X} (Count={command[2]>>4}, Pattern={command[2]&0x0F})\n"
        content += f"  [3] Buzzer Pitch:   0x{command[3]:02X} (PitchA={command[3]>>4}, PitchB={command[3]&0x0F})\n"
        content += f"  [4] LED RY Control: 0x{command[4]:02X} (Red={command[4]>>4}, Yellow={command[4]&0x0F})\n"
        content += f"  [5] LED G Control:  0x{command[5]:02X} (Green={command[5]>>4})\n"
        content += f"  [6] Reserved:       0x{command[6]:02X}\n"
        content += f"  [7] Reserved:       0x{command[7]:02X}\n"
        
        self.command_text.config(state=tk.NORMAL)
        self.command_text.delete(1.0, tk.END)
        self.command_text.insert(1.0, content)
        self.command_text.config(state=tk.DISABLED)
        
        # Store for copying
        self.last_hex_format = hex_format

    def check_connection(self):
        """Check device connection status periodically"""
        self.controller.check_and_connect()
        
        if self.controller.is_connected:
            self.status_label.config(text="Device Connected ✓", foreground="green")
        else:
            self.status_label.config(text="Waiting for device...", foreground="orange")
        
        self.root.after(1000, self.check_connection)

    def refresh_connection(self):
        """Manual refresh to detect device"""
        if self.controller.check_and_connect():
            messagebox.showinfo("Success", "Device connected!")
        else:
            messagebox.showwarning("Info", "Device not found. Please plug it in.")

    def apply_led(self):
        """Apply LED settings - 3-color device"""
        color_name = self.led_color_var.get()
        pattern_name = self.led_pattern_var.get()
        
        # Pattern mapping
        pattern_map = {
            "Off": 0,
            "Lit": 1,
            "Pattern 1": 2,
            "Pattern 2": 3,
            "Pattern 3": 4,
            "Pattern 4": 5,
            "Pattern 5": 6,
            "Pattern 6": 7,
            "Keep Current": 15,
        }
        pattern = pattern_map.get(pattern_name, 0)
        
        # Map color to red/yellow/green (3 colors only)
        if color_name == "Red":
            success, command = self.controller.set_light(pattern, 0, 0)
        elif color_name == "Yellow":
            success, command = self.controller.set_light(0, pattern, 0)
        elif color_name == "Green":
            success, command = self.controller.set_light(0, 0, pattern)
        else:  # Off
            success, command = self.controller.set_light(0, 0, 0)
        
        desc = f"LED: {color_name} + {pattern_name}"
        self.display_command(command, desc)
        
        if success:
            messagebox.showinfo("Success", "LED command sent!")
        else:
            messagebox.showerror("Error", "Device not found or failed to send command.")

    def apply_buzzer(self):
        """Apply buzzer settings - using SetBuz structure"""
        pattern_name = self.buzzer_pattern_var.get()
        count_name = self.buzzer_count_var.get()
        
        # Pattern mapping
        pattern_map = {
            "Stop": 0,
            "Continuous": 1,
            "Sweep": 2,
            "Intermittent": 3,
            "Weak Caution": 4,
            "Strong Caution": 5,
            "Shining Star": 6,
            "London Bridge": 7,
            "Keep Current": 15,
        }
        
        # Count mapping
        count_map = {
            "Continuous": 0,
            "1 time": 1,
            "2 times": 2,
            "3 times": 3,
            "4 times": 4,
            "5 times": 5,
            "6 times": 6,
            "7 times": 7,
            "8 times": 8,
            "9 times": 9,
            "10 times": 10,
            "11 times": 11,
            "12 times": 12,
            "13 times": 13,
            "14 times": 14,
            "Keep Current": 15,
        }
        
        buz_pattern = pattern_map.get(pattern_name, 0)
        buz_count = count_map.get(count_name, 0)
        
        success, command = self.controller.set_buzzer(buz_pattern, buz_count)
        
        desc = f"Buzzer: {pattern_name} x {count_name}"
        self.display_command(command, desc)
        
        if success:
            messagebox.showinfo("Success", "Buzzer command sent!")
        else:
            messagebox.showerror("Error", "Device not found or failed to send command.")

    def reset_device(self):
        """Reset device"""
        success, command = self.controller.reset()
        self.display_command(command, "Reset: LED Off, Buzzer Stop")
        
        if success:
            messagebox.showinfo("Success", "Reset command sent!")
        else:
            messagebox.showerror("Error", "Device not found or failed to send command.")

    def quick_red(self):
        """Quick action: Red light ON"""
        success, command = self.controller.set_light(1, 0, 0)
        self.display_command(command, "Quick: Red ON")
        if success:
            messagebox.showinfo("Success", "Red ON")
        else:
            messagebox.showerror("Error", "Failed to send!")

    def quick_green(self):
        """Quick action: Green light ON"""
        success, command = self.controller.set_light(0, 0, 1)
        self.display_command(command, "Quick: Green ON")
        if success:
            messagebox.showinfo("Success", "Green ON")
        else:
            messagebox.showerror("Error", "Failed to send!")

    def quick_blue(self):
        """Quick action: Yellow light ON (Blue not available on 3-color device)"""
        success, command = self.controller.set_light(0, 1, 0)
        self.display_command(command, "Quick: Yellow ON")
        if success:
            messagebox.showinfo("Success", "Yellow ON")
        else:
            messagebox.showerror("Error", "Failed to send!")

    def quick_yellow(self):
        """Quick action: Yellow light ON"""
        success, command = self.controller.set_light(0, 1, 0)
        self.display_command(command, "Quick: Yellow ON")
        if success:
            messagebox.showinfo("Success", "Yellow ON")
        else:
            messagebox.showerror("Error", "Failed to send!")

    def quick_red_yellow(self):
        """Quick action: Red + Yellow ON"""
        success, command = self.controller.set_light(1, 1, 0)
        self.display_command(command, "Quick: Red + Yellow ON")
        if success:
            messagebox.showinfo("Success", "Red + Yellow ON")
        else:
            messagebox.showerror("Error", "Failed to send!")

    def quick_yellow_green(self):
        """Quick action: Yellow + Green ON"""
        success, command = self.controller.set_light(0, 1, 1)
        self.display_command(command, "Quick: Yellow + Green ON")
        if success:
            messagebox.showinfo("Success", "Yellow + Green ON")
        else:
            messagebox.showerror("Error", "Failed to send!")

    def quick_red_green(self):
        """Quick action: Red + Green ON"""
        success, command = self.controller.set_light(1, 0, 1)
        self.display_command(command, "Quick: Red + Green ON")
        if success:
            messagebox.showinfo("Success", "Red + Green ON")
        else:
            messagebox.showerror("Error", "Failed to send!")

    def quick_all(self):
        """Quick action: All lights ON (Red + Yellow + Green)"""
        success, command = self.controller.set_light(1, 1, 1)
        self.display_command(command, "Quick: All Lights ON")
        if success:
            messagebox.showinfo("Success", "All Lights ON")
        else:
            messagebox.showerror("Error", "Failed to send!")

    def copy_hex_to_clipboard(self):
        """Copy hex format to clipboard"""
        if self.last_hex_format:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.last_hex_format)
            messagebox.showinfo("Success", f"Copied to clipboard:\n{self.last_hex_format}")
        else:
            messagebox.showwarning("Warning", "No command to copy yet. Execute a command first.")

    def scenario_red_alarm(self):
        """Scenario: Red light + alarm sound"""
        buzz_pattern = BUZZER_PATTERNS["Strong Caution"]
        buzz_count = BUZZER_COUNTS["Continuous"]
        
        # Red LED only
        success, command = self.controller.set_light_and_buzzer(1, 0, 0, buzz_pattern, buzz_count)
        
        self.display_command(command, "Scenario: Red Light + Strong Caution Alarm")
        
        if success:
            messagebox.showinfo("Success", "Scenario activated: Red Light + Alarm!")
        else:
            messagebox.showerror("Error", "Failed to send scenario commands.")

    def scenario_green_alarm(self):
        """Scenario: Green light + success sound"""
        buzz_pattern = BUZZER_PATTERNS["Weak Caution"]
        buzz_count = BUZZER_COUNTS["Continuous"]
        
        # Green LED only
        success, command = self.controller.set_light_and_buzzer(0, 0, 1, buzz_pattern, buzz_count)
        
        self.display_command(command, "Scenario: Green Light + Weak Caution Sound")
        
        if success:
            messagebox.showinfo("Success", "Scenario activated: Green Light + Sound!")
        else:
            messagebox.showerror("Error", "Failed to send scenario commands.")

    def scenario_red_beep(self):
        """Scenario: Red light + continuous beep"""
        buzz_pattern = BUZZER_PATTERNS["Continuous"]
        buzz_count = BUZZER_COUNTS["Continuous"]
        
        # Red LED only
        success, command = self.controller.set_light_and_buzzer(1, 0, 0, buzz_pattern, buzz_count)
        
        self.display_command(command, "Scenario: Red Light + Continuous Beep")
        
        if success:
            messagebox.showinfo("Success", "Scenario activated: Red Light + Continuous Beep!")
        else:
            messagebox.showerror("Error", "Failed to send scenario commands.")

    def scenario_green_beep(self):
        """Scenario: Green light + continuous beep"""
        buzz_pattern = BUZZER_PATTERNS["Continuous"]
        buzz_count = BUZZER_COUNTS["Continuous"]
        
        # Green LED only
        success, command = self.controller.set_light_and_buzzer(0, 0, 1, buzz_pattern, buzz_count)
        
        self.display_command(command, "Scenario: Green Light + Continuous Beep")
        
        if success:
            messagebox.showinfo("Success", "Scenario activated: Green Light + Continuous Beep!")
        else:
            messagebox.showerror("Error", "Failed to send scenario commands.")


# ==================== Main ====================
if __name__ == "__main__":
    root = tk.Tk()
    app = PatliteGUI(root)
    root.mainloop()
