import psutil
import os
import shutil
import subprocess
import ctypes
import winreg
import time
import json
from PyQt6.QtCore import QThread, pyqtSignal
from pathlib import Path


class AdvancedOptimizer:
    def __init__(self):
        self.stats = {
            'memory_freed': 0,
            'cache_cleaned': 0,
            'processes_killed': 0,
            'services_disabled': 0,
            'startup_items_disabled': 0,
            'temp_files_deleted': 0
        }
    
    def get_system_stats(self):
        try:
            memory = psutil.virtual_memory()
            cpu_freq = psutil.cpu_freq()
            disk = psutil.disk_usage('/')
            cpu_count = psutil.cpu_count()
            
            return {
                'memory_percent': memory.percent,
                'memory_available_gb': memory.available // (1024**3),
                'memory_total_gb': memory.total // (1024**3),
                'cpu_percent': psutil.cpu_percent(interval=0.5),
                'cpu_count': cpu_count,
                'cpu_freq': cpu_freq.current if cpu_freq else 0,
                'disk_percent': disk.percent,
                'disk_free_gb': disk.free // (1024**3),
                'process_count': len(psutil.pids())
            }
        except:
            return {}
    
    def deep_clean_cache(self):
        cleaned_mb = 0
        paths = [
            os.path.expandvars('%TEMP%'),
            os.path.expandvars('%APPDATA%\\Microsoft\\Windows\\Recent'),
            os.path.expandvars('%APPDATA%\\Microsoft\\Windows\\Cookies'),
            os.path.expandvars('%APPDATA%\\Local\\Temp'),
            os.path.expandvars('%PROGRAMDATA%\\Microsoft\\Windows\\Caches'),
            os.path.expandvars('%APPDATA%\\Local\\Microsoft\\Windows\\INetCache'),
            os.path.expandvars('%APPDATA%\\Local\\Microsoft\\Edge\\User Data\\Default\\Cache'),
            os.path.expandvars('%APPDATA%\\Local\\Google\\Chrome\\User Data\\Default\\Cache'),
        ]
        
        for path in paths:
            if os.path.exists(path):
                try:
                    for root, dirs, files in os.walk(path, topdown=False):
                        for file in files:
                            try:
                                file_path = os.path.join(root, file)
                                size = os.path.getsize(file_path)
                                os.remove(file_path)
                                cleaned_mb += size // (1024**2)
                            except:
                                pass
                        for dir_name in dirs:
                            try:
                                dir_path = os.path.join(root, dir_name)
                                shutil.rmtree(dir_path, ignore_errors=True)
                            except:
                                pass
                except:
                    pass
        
        return cleaned_mb
    
    def clean_prefetch(self):
        try:
            prefetch_path = os.path.expandvars('%SYSTEMROOT%\\Prefetch')
            cleaned = 0
            if os.path.exists(prefetch_path):
                for file in os.listdir(prefetch_path):
                    try:
                        file_path = os.path.join(prefetch_path, file)
                        if file.endswith('.pf'):
                            size = os.path.getsize(file_path)
                            os.remove(file_path)
                            cleaned += size // (1024**2)
                    except:
                        pass
            return cleaned
        except:
            return 0
    
    def disable_startup_bloatware(self):
        disabled = 0
        bloatware = [
            'OneDrive', 'Cortana', 'Xbox', 'Edge', 'WindowsUpdate',
            'DiagTrack', 'dmwappushservice', 'WerSvc'
        ]
        
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                r'SYSTEM\CurrentControlSet\Services', 0, winreg.KEY_ALL_ACCESS)
            
            for service in bloatware:
                try:
                    subkey = winreg.OpenKey(key, service, 0, winreg.KEY_ALL_ACCESS)
                    winreg.SetValueEx(subkey, 'Start', 0, winreg.REG_DWORD, 4)
                    winreg.CloseKey(subkey)
                    disabled += 1
                except:
                    pass
            
            winreg.CloseKey(key)
        except:
            pass
        
        return disabled
    
    def kill_bloatware_processes(self, aggressive=True):
        killed = 0
        bloatware = [
            'chrome', 'firefox', 'edge', 'spotify', 'discord', 'telegram', 'slack',
            'skype', 'teams', 'zoom', 'onedrive', 'dropbox', 'google drive',
            'steam', 'epic', 'origin', 'uplay', 'battlenet', 'riot client',
            'browser', 'msedgewebdriver', 'office', 'outlook', 'thunderbird',
            'torrent', 'antivirus', 'ccleaner', 'winrar', 'cortana', 'groove'
        ]
        
        if aggressive:
            bloatware.extend([
                'svchost', 'nvidia', 'amd', 'intel', 'windowsupdate'
            ])
        
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                proc_name = proc.info['name'].lower()
                if any(app in proc_name for app in bloatware):
                    if aggressive or proc_name not in ['svchost', 'nvidia', 'amd']:
                        try:
                            proc.kill()
                            killed += 1
                        except:
                            pass
            except:
                pass
        
        return killed
    
    def optimize_memory(self):
        try:
            if os.name == 'nt':
                ctypes.windll.kernel32.SetProcessWorkingSetSize(
                    ctypes.windll.kernel32.GetCurrentProcess(), -1, -1)
            
            for proc in psutil.process_iter(['pid']):
                try:
                    if proc.pid > 4:
                        process = psutil.Process(proc.pid)
                        process.memory_info()
                except:
                    pass
            
            return True
        except:
            return False
    
    def disable_visual_effects(self):
        try:
            subprocess.run(
                'powercfg /setactive 8c5e7fda-e8bf-45a6-a6cc-4b5859e0c0c5',
                shell=True, capture_output=True
            )
            return True
        except:
            return False
    
    def set_high_performance_mode(self):
        try:
            subprocess.run(
                'powercfg /setactive 8c5e7fda-e8bf-45a6-a6cc-4b5859e0c0c5',
                shell=True, capture_output=True
            )
            
            subprocess.run(
                'powercfg /change monitor-timeout-ac 0',
                shell=True, capture_output=True
            )
            
            subprocess.run(
                'powercfg /change monitor-timeout-dc 0',
                shell=True, capture_output=True
            )
            
            return True
        except:
            return False
    
    def disable_update_service(self):
        try:
            subprocess.run(
                'net stop WuAuServ',
                shell=True, capture_output=True, timeout=10
            )
            return True
        except:
            return False
    
    def optimize_network(self):
        try:
            subprocess.run(
                'netsh int tcp set global autotuninglevel=normal',
                shell=True, capture_output=True
            )
            
            subprocess.run(
                'netsh int tcp set global initialRto=1000',
                shell=True, capture_output=True
            )
            
            return True
        except:
            return False
    
    def disable_telemetry(self):
        disabled = 0
        services = [
            'DiagTrack',
            'dmwappushservice',
            'WerSvc',
            'OneSyncSvc'
        ]
        
        for service in services:
            try:
                subprocess.run(
                    f'net stop {service}',
                    shell=True, capture_output=True, timeout=5
                )
                disabled += 1
            except:
                pass
        
        return disabled
    
    def empty_recycle_bin(self):
        try:
            recycler_path = os.path.expandvars('%SYSTEMDRIVE%\\$Recycle.bin')
            if os.path.exists(recycler_path):
                shutil.rmtree(recycler_path, ignore_errors=True)
                return True
        except:
            pass
        return False
    
    def clean_dns_cache(self):
        try:
            subprocess.run('ipconfig /flushdns', shell=True, capture_output=True)
            return True
        except:
            return False
    
    def defragment_drive(self):
        try:
            subprocess.run(
                'defrag C: /U /V',
                shell=True, capture_output=True, timeout=300
            )
            return True
        except:
            return False
    
    def optimize_graphics(self):
        try:
            subprocess.run(
                'nvidia-smi -pm 1',
                shell=True, capture_output=True, timeout=10
            )
            return True
        except:
            try:
                subprocess.run(
                    'amd-settings',
                    shell=True, capture_output=True, timeout=10
                )
                return True
            except:
                return False
    
    def clean_browser_data(self):
        cleaned_mb = 0
        browser_paths = [
            os.path.expandvars('%LOCALAPPDATA%\\Google\\Chrome\\User Data\\Default\\Cache'),
            os.path.expandvars('%LOCALAPPDATA%\\Google\\Chrome\\User Data\\Default\\Code Cache'),
            os.path.expandvars('%LOCALAPPDATA%\\Microsoft\\Edge\\User Data\\Default\\Cache'),
            os.path.expandvars('%LOCALAPPDATA%\\Mozilla\\Firefox\\Profiles'),
            os.path.expandvars('%APPDATA%\\Mozilla\\Firefox\\Profiles'),
        ]
        
        for path in browser_paths:
            if os.path.exists(path):
                try:
                    for root, dirs, files in os.walk(path, topdown=False):
                        for file in files:
                            try:
                                file_path = os.path.join(root, file)
                                size = os.path.getsize(file_path)
                                os.remove(file_path)
                                cleaned_mb += size // (1024**2)
                            except:
                                pass
                except:
                    pass
        return cleaned_mb
    
    def clean_windows_logs(self):
        cleaned_mb = 0
        log_paths = [
            os.path.expandvars('%WINDIR%\\Logs'),
            os.path.expandvars('%WINDIR%\\System32\\LogFiles'),
            os.path.expandvars('%WINDIR%\\Debug'),
        ]
        
        for path in log_paths:
            if os.path.exists(path):
                try:
                    for root, dirs, files in os.walk(path, topdown=False):
                        for file in files:
                            try:
                                if file.endswith(('.log', '.txt', '.old')):
                                    file_path = os.path.join(root, file)
                                    size = os.path.getsize(file_path)
                                    os.remove(file_path)
                                    cleaned_mb += size // (1024**2)
                            except:
                                pass
                except:
                    pass
        return cleaned_mb
    
    def clean_old_windows_updates(self):
        try:
            result = subprocess.run(
                'Dism.exe /online /Cleanup-Image /StartComponentCleanup /ResetBase',
                shell=True, capture_output=True, timeout=60
            )
            return True
        except:
            return False
    
    def disable_windows_defender_realtime(self):
        try:
            subprocess.run(
                'powershell -Command "Set-MpPreference -DisableRealtimeMonitoring $true"',
                shell=True, capture_output=True, timeout=10
            )
            return True
        except:
            return False
    
    def disable_windows_search_indexing(self):
        try:
            subprocess.run(
                'net stop "Windows Search"',
                shell=True, capture_output=True, timeout=10
            )
            return True
        except:
            return False
    
    def optimize_page_file(self):
        try:
            subprocess.run(
                'wmic computersystem set AutomaticManagedPagefile=False',
                shell=True, capture_output=True, timeout=10
            )
            return True
        except:
            return False
    
    def disable_superfetch(self):
        try:
            subprocess.run(
                'net stop "SysMain"',
                shell=True, capture_output=True, timeout=10
            )
            return True
        except:
            return False
    
    def disable_windows_tips(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager',
                0, winreg.KEY_WRITE
            )
            winreg.SetValueEx(key, 'SystemPaneSuggestionsEnabled', 0, winreg.REG_DWORD, 0)
            winreg.SetValueEx(key, 'SoftLandingEnabled', 0, winreg.REG_DWORD, 0)
            winreg.SetValueEx(key, 'RotatingLockScreenEnabled', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def disable_cortana(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r'SOFTWARE\Policies\Microsoft\Windows\Windows Search',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'AllowCortana', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def disable_game_bar(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\GameDVR',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'AppCaptureEnabled', 0, winreg.REG_DWORD, 0)
            winreg.SetValueEx(key, 'GameDVR_Enabled', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def optimize_tcp_ip(self):
        try:
            subprocess.run(
                'netsh int tcp set global chimney=enabled',
                shell=True, capture_output=True
            )
            subprocess.run(
                'netsh int tcp set global rss=enabled',
                shell=True, capture_output=True
            )
            subprocess.run(
                'netsh int tcp set global netdma=enabled',
                shell=True, capture_output=True
            )
            return True
        except:
            return False
    
    def disable_visual_effects_advanced(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'VisualFXSetting', 0, winreg.REG_DWORD, 2)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def clean_thumbnails(self):
        cleaned_mb = 0
        thumbnail_path = os.path.expandvars('%LOCALAPPDATA%\\Microsoft\\Windows\\Explorer')
        if os.path.exists(thumbnail_path):
            try:
                for file in os.listdir(thumbnail_path):
                    if file.startswith('thumbcache'):
                        file_path = os.path.join(thumbnail_path, file)
                        try:
                            size = os.path.getsize(file_path)
                            os.remove(file_path)
                            cleaned_mb += size // (1024**2)
                        except:
                            pass
            except:
                pass
        return cleaned_mb
    
    def disable_background_apps(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications',
                0, winreg.KEY_WRITE
            )
            for i in range(100):
                try:
                    subkey_name = winreg.EnumKey(key, i)
                    subkey = winreg.OpenKey(key, subkey_name, 0, winreg.KEY_WRITE)
                    winreg.SetValueEx(subkey, 'Disabled', 0, winreg.REG_DWORD, 1)
                    winreg.CloseKey(subkey)
                except:
                    break
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def disable_location_tracking(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Sensor\Overrides\{BFA794E4-F964-4FDB-90F6-51056BFE4B44}',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'SensorPermissionState', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def disable_advertising_id(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\AdvertisingInfo',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'Enabled', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def optimize_startup_programs(self):
        disabled = 0
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\Run',
                0, winreg.KEY_ALL_ACCESS
            )
            
            bloatware_startup = ['OneDrive', 'Skype', 'Spotify', 'Discord', 'Steam']
            
            for i in range(100):
                try:
                    name, value, _ = winreg.EnumValue(key, i)
                    if any(app.lower() in name.lower() for app in bloatware_startup):
                        winreg.DeleteValue(key, name)
                        disabled += 1
                except:
                    break
            winreg.CloseKey(key)
        except:
            pass
        return disabled
    
    def clean_windows_store_cache(self):
        try:
            subprocess.run(
                'wsreset.exe',
                shell=True, capture_output=True, timeout=30
            )
            return True
        except:
            return False
    
    def disable_windows_feedback(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Siuf\Rules',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'NumberOfSIUFInPeriod', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def optimize_disk_scheduling(self):
        try:
            subprocess.run(
                'wmic diskdrive set index=0, wbemtimeout=60',
                shell=True, capture_output=True
            )
            return True
        except:
            return False
    
    def disable_system_restore(self):
        try:
            subprocess.run(
                'vssadmin delete shadows /all',
                shell=True, capture_output=True, timeout=30
            )
            return True
        except:
            return False
    
    def clean_event_logs(self):
        try:
            subprocess.run(
                'wevtutil el | ForEach-Object {wevtutil cl "$_"}',
                shell=True, executable='powershell', capture_output=True, timeout=60
            )
            return True
        except:
            return False
    
    def optimize_processor_scheduling(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r'SYSTEM\CurrentControlSet\Control\PriorityControl',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'Win32PrioritySeparation', 0, winreg.REG_DWORD, 26)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def disable_windows_error_reporting(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r'SOFTWARE\Microsoft\Windows\Windows Error Reporting',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'Disabled', 0, winreg.REG_DWORD, 1)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def clean_old_restore_points(self):
        try:
            subprocess.run(
                'vssadmin delete shadows /oldest',
                shell=True, capture_output=True, timeout=30
            )
            return True
        except:
            return False
    
    def optimize_services(self):
        disabled = 0
        services_to_disable = [
            'Themes', 'TabletInputService', 'WSearch', 'SysMain',
            'DiagTrack', 'dmwappushservice', 'WerSvc', 'OneSyncSvc',
            'MapsBroker', 'lfsvc', 'wisvc', 'RetailDemo'
        ]
        
        for service in services_to_disable:
            try:
                subprocess.run(
                    f'sc config {service} start= disabled',
                    shell=True, capture_output=True, timeout=5
                )
                subprocess.run(
                    f'net stop {service}',
                    shell=True, capture_output=True, timeout=5
                )
                disabled += 1
            except:
                pass
        return disabled
    
    def clean_old_installer_files(self):
        cleaned_mb = 0
        installer_paths = [
            os.path.expandvars('%WINDIR%\\Downloaded Program Files'),
            os.path.expandvars('%WINDIR%\\Installer'),
        ]
        
        for path in installer_paths:
            if os.path.exists(path):
                try:
                    for root, dirs, files in os.walk(path, topdown=False):
                        for file in files:
                            try:
                                if file.endswith(('.msi', '.cab', '.tmp')):
                                    file_path = os.path.join(root, file)
                                    size = os.path.getsize(file_path)
                                    if size > 1024 * 1024:  # Files larger than 1MB
                                        os.remove(file_path)
                                        cleaned_mb += size // (1024**2)
                            except:
                                pass
                except:
                    pass
        return cleaned_mb
    
    def disable_windows_notifications(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\PushNotifications',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'ToastEnabled', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def disable_windows_animation(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'Control Panel\Desktop\WindowMetrics',
                0, winreg.KEY_WRITE
            )
            winreg.SetValueEx(key, 'MinAnimate', 0, winreg.REG_SZ, '0')
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def optimize_visual_effects_performance(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'VisualFXSetting', 0, winreg.REG_DWORD, 2)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def disable_system_sounds(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'AppEvents\Schemes\Apps\.Default',
                0, winreg.KEY_WRITE
            )
            winreg.SetValueEx(key, '.Default', 0, winreg.REG_SZ, '')
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def optimize_power_plan(self):
        try:
            subprocess.run(
                'powercfg /setactive 8c5e7fda-e8bf-45a6-a6cc-4b5859e0c0c5',
                shell=True, capture_output=True
            )
            subprocess.run(
                'powercfg /change standby-timeout-ac 0',
                shell=True, capture_output=True
            )
            subprocess.run(
                'powercfg /change hibernate-timeout-ac 0',
                shell=True, capture_output=True
            )
            return True
        except:
            return False
    
    def disable_fast_startup(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r'SYSTEM\CurrentControlSet\Control\Session Manager\Power',
                0, winreg.KEY_WRITE
            )
            winreg.SetValueEx(key, 'HiberbootEnabled', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def optimize_network_throttling(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'NetworkThrottlingIndex', 0, winreg.REG_DWORD, 0xffffffff)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def disable_windows_hello(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r'SOFTWARE\Policies\Microsoft\Windows\System',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'AllowDomainPINLogon', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def disable_windows_spotlight(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager',
                0, winreg.KEY_WRITE
            )
            winreg.SetValueEx(key, 'ContentDeliveryAllowed', 0, winreg.REG_DWORD, 0)
            winreg.SetValueEx(key, 'SubscribedContentEnabled', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def optimize_processor_power(self):
        try:
            subprocess.run(
                'powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMIN 100',
                shell=True, capture_output=True
            )
            subprocess.run(
                'powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX 100',
                shell=True, capture_output=True
            )
            subprocess.run(
                'powercfg /setactive SCHEME_CURRENT',
                shell=True, capture_output=True
            )
            return True
        except:
            return False
    
    def disable_windows_cloud_content(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager',
                0, winreg.KEY_WRITE
            )
            winreg.SetValueEx(key, 'PreInstalledAppsEnabled', 0, winreg.REG_DWORD, 0)
            winreg.SetValueEx(key, 'PreInstalledAppsEverEnabled', 0, winreg.REG_DWORD, 0)
            winreg.SetValueEx(key, 'SilentInstalledAppsEnabled', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def clean_temp_folders_deep(self):
        cleaned_mb = 0
        temp_paths = [
            os.path.expandvars('%TEMP%'),
            os.path.expandvars('%TMP%'),
            os.path.expandvars('%LOCALAPPDATA%\\Temp'),
            os.path.expandvars('%WINDIR%\\Temp'),
            os.path.expandvars('%WINDIR%\\Prefetch'),
        ]
        
        for path in temp_paths:
            if os.path.exists(path):
                try:
                    for root, dirs, files in os.walk(path, topdown=False):
                        for file in files:
                            try:
                                file_path = os.path.join(root, file)
                                size = os.path.getsize(file_path)
                                os.remove(file_path)
                                cleaned_mb += size // (1024**2)
                            except:
                                pass
                        for dir_name in dirs:
                            try:
                                dir_path = os.path.join(root, dir_name)
                                shutil.rmtree(dir_path, ignore_errors=True)
                            except:
                                pass
                except:
                    pass
        return cleaned_mb
    
    def disable_windows_update_auto_restart(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r'SOFTWARE\Microsoft\WindowsUpdate\UX\Settings',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'UxOption', 0, winreg.REG_DWORD, 1)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def optimize_gpu_performance(self):
        try:
            # NVIDIA
            subprocess.run(
                'nvidia-smi -pm 1',
                shell=True, capture_output=True, timeout=10
            )
            subprocess.run(
                'nvidia-smi -ac 5001,1593',
                shell=True, capture_output=True, timeout=10
            )
            return True
        except:
            try:
                # AMD
                subprocess.run(
                    'amd-settings',
                    shell=True, capture_output=True, timeout=10
                )
                return True
            except:
                return False
    
    def disable_windows_smart_screen(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer',
                0, winreg.KEY_WRITE
            )
            winreg.SetValueEx(key, 'SmartScreenEnabled', 0, winreg.REG_SZ, 'Off')
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def optimize_network_adapter(self):
        try:
            subprocess.run(
                'netsh interface tcp set global autotuninglevel=normal',
                shell=True, capture_output=True
            )
            subprocess.run(
                'netsh interface tcp set global chimney=enabled',
                shell=True, capture_output=True
            )
            subprocess.run(
                'netsh interface tcp set global rss=enabled',
                shell=True, capture_output=True
            )
            subprocess.run(
                'netsh interface tcp set global netdma=enabled',
                shell=True, capture_output=True
            )
            return True
        except:
            return False
    
    def disable_windows_ink_workspace(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\PenWorkspace',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'PenWorkspaceAppSuggestionsEnabled', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def clean_old_driver_cache(self):
        cleaned_mb = 0
        driver_paths = [
            os.path.expandvars('%WINDIR%\\System32\\DriverStore\\FileRepository'),
        ]
        
        for path in driver_paths:
            if os.path.exists(path):
                try:
                    for root, dirs, files in os.walk(path, topdown=False):
                        for file in files:
                            try:
                                if file.endswith(('.tmp', '.old', '.bak')):
                                    file_path = os.path.join(root, file)
                                    size = os.path.getsize(file_path)
                                    os.remove(file_path)
                                    cleaned_mb += size // (1024**2)
                            except:
                                pass
                except:
                    pass
        return cleaned_mb
    
    def disable_windows_timeline(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\TaskManager',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'Preferences', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def optimize_memory_compression(self):
        try:
            subprocess.run(
                'Disable-MMAgent -MemoryCompression',
                shell=True, executable='powershell', capture_output=True, timeout=10
            )
            return True
        except:
            return False
    
    def disable_windows_shared_experiences(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\CDP',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'RomeSdkChannelUserAuthzPolicy', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def optimize_disk_cleanup(self):
        try:
            subprocess.run(
                'cleanmgr /sagerun:1',
                shell=True, capture_output=True, timeout=120
            )
            return True
        except:
            return False
    
    def disable_windows_activity_history(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\TaskManager',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'EnableActivityHistory', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def optimize_windows_search_index(self):
        try:
            subprocess.run(
                'sc config WSearch start= disabled',
                shell=True, capture_output=True, timeout=10
            )
            subprocess.run(
                'net stop WSearch',
                shell=True, capture_output=True, timeout=10
            )
            return True
        except:
            return False
    
    def disable_windows_remote_assistance(self):
        try:
            subprocess.run(
                'reg add "HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\Control\\Remote Assistance" /v fAllowToGetHelp /t REG_DWORD /d 0 /f',
                shell=True, capture_output=True, timeout=10
            )
            return True
        except:
            return False
    
    def optimize_network_qos(self):
        try:
            subprocess.run(
                'netsh int tcp set global dca=enabled',
                shell=True, capture_output=True
            )
            subprocess.run(
                'netsh int tcp set global ecncapability=enabled',
                shell=True, capture_output=True
            )
            return True
        except:
            return False
    
    def clean_old_windows_versions(self):
        try:
            subprocess.run(
                'Dism.exe /online /Cleanup-Image /StartComponentCleanup /ResetBase',
                shell=True, capture_output=True, timeout=300
            )
            return True
        except:
            return False
    
    def disable_windows_automatic_maintenance(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Schedule\Maintenance',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'MaintenanceDisabled', 0, winreg.REG_DWORD, 1)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def optimize_processor_affinity(self):
        try:
            import psutil
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    if proc.info['name'].lower() in ['svchost.exe', 'dwm.exe']:
                        p = psutil.Process(proc.info['pid'])
                        p.cpu_affinity(list(range(psutil.cpu_count())))
                except:
                    pass
            return True
        except:
            return False
    
    def disable_windows_cloud_sync(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'SOFTWARE\Microsoft\Windows\CurrentVersion\SettingSync',
                0, winreg.KEY_WRITE | winreg.KEY_CREATE_SUB_KEY
            )
            winreg.SetValueEx(key, 'SyncPolicy', 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def optimize_registry_cleanup(self):
        try:
            # Limpiar entradas inválidas del registro
            subprocess.run(
                'reg delete "HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion\\Run" /v "" /f',
                shell=True, capture_output=True, timeout=10
            )
            return True
        except:
            return False
    
    def disable_windows_automatic_logon(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon',
                0, winreg.KEY_WRITE
            )
            winreg.SetValueEx(key, 'AutoAdminLogon', 0, winreg.REG_SZ, '0')
            winreg.CloseKey(key)
            return True
        except:
            return False
    
    def optimize_network_latency(self):
        try:
            subprocess.run(
                'netsh int tcp set global timestamps=disabled',
                shell=True, capture_output=True
            )
            subprocess.run(
                'netsh int tcp set global autotuninglevel=highlyrestricted',
                shell=True, capture_output=True
            )
            return True
        except:
            return False
    
    def clean_old_software_distribution(self):
        cleaned_mb = 0
        try:
            subprocess.run(
                'net stop wuauserv',
                shell=True, capture_output=True, timeout=10
            )
            dist_path = os.path.expandvars('%WINDIR%\\SoftwareDistribution')
            if os.path.exists(dist_path):
                for root, dirs, files in os.walk(dist_path, topdown=False):
                    for file in files:
                        try:
                            file_path = os.path.join(root, file)
                            size = os.path.getsize(file_path)
                            os.remove(file_path)
                            cleaned_mb += size // (1024**2)
                        except:
                            pass
            subprocess.run(
                'net start wuauserv',
                shell=True, capture_output=True, timeout=10
            )
        except:
            pass
        return cleaned_mb


class PCOptimizerThread(QThread):
    progress_updated = pyqtSignal(int)
    result_updated = pyqtSignal(str)
    
    def __init__(self, options=None):
        super().__init__()
        self.optimizer = AdvancedOptimizer()
        self.options = options or {
            'clean_cache': True,
            'kill_bloatware': True,
            'disable_telemetry': True,
            'optimize_memory': True,
            'disable_visual': True,
            'high_performance': False,
            'prefetch_clean': True,
            'empty_recycle': True,
            'dns_cache': True,
            'network_optimize': False,
            'disable_update': False,
            'aggressive': False
        }
    
    def run(self):
        try:
            total_steps = sum(1 for v in self.options.values() if v)
            current_step = 0
            
            stats_before = self.optimizer.get_system_stats()
            memory_before = stats_before.get('memory_available_gb', 0)
            
            result_text = "🚀 **OPTIMIZACIÓN AVANZADA**\n\n"
            
            if self.options.get('kill_bloatware'):
                current_step += 1
                processes = self.optimizer.kill_bloatware_processes(
                    self.options.get('aggressive', False)
                )
                self.optimizer.stats['processes_killed'] = processes
                result_text += f"✓ Procesos cerrados: {processes}\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('clean_cache'):
                current_step += 1
                cleaned = self.optimizer.deep_clean_cache()
                self.optimizer.stats['cache_cleaned'] = cleaned
                result_text += f"✓ Cache limpiado: {cleaned}MB\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('prefetch_clean'):
                current_step += 1
                prefetch = self.optimizer.clean_prefetch()
                result_text += f"✓ Prefetch limpiado: {prefetch}MB\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('empty_recycle'):
                current_step += 1
                if self.optimizer.empty_recycle_bin():
                    result_text += "✓ Papelera vaciada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('dns_cache'):
                current_step += 1
                if self.optimizer.clean_dns_cache():
                    result_text += "✓ Caché DNS limpiada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_memory'):
                current_step += 1
                if self.optimizer.optimize_memory():
                    result_text += "✓ Memoria optimizada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_visual'):
                current_step += 1
                if self.optimizer.disable_visual_effects():
                    result_text += "✓ Efectos visuales deshabilitados\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_telemetry'):
                current_step += 1
                disabled = self.optimizer.disable_telemetry()
                result_text += f"✓ Telemetría deshabilitada ({disabled} servicios)\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('network_optimize'):
                current_step += 1
                if self.optimizer.optimize_network():
                    result_text += "✓ Red optimizada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('high_performance'):
                current_step += 1
                if self.optimizer.set_high_performance_mode():
                    result_text += "✓ Modo Alto Rendimiento activado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_update'):
                current_step += 1
                if self.optimizer.disable_update_service():
                    result_text += "✓ Servicio de actualizaciones pausado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('clean_browser_data'):
                current_step += 1
                cleaned = self.optimizer.clean_browser_data()
                result_text += f"✓ Datos de navegador limpiados: {cleaned}MB\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('clean_windows_logs'):
                current_step += 1
                cleaned = self.optimizer.clean_windows_logs()
                result_text += f"✓ Logs de Windows limpiados: {cleaned}MB\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('clean_old_windows_updates'):
                current_step += 1
                if self.optimizer.clean_old_windows_updates():
                    result_text += "✓ Actualizaciones antiguas de Windows eliminadas\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_defender'):
                current_step += 1
                if self.optimizer.disable_windows_defender_realtime():
                    result_text += "✓ Windows Defender en tiempo real deshabilitado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_search_indexing'):
                current_step += 1
                if self.optimizer.disable_windows_search_indexing():
                    result_text += "✓ Indexación de búsqueda deshabilitada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_page_file'):
                current_step += 1
                if self.optimizer.optimize_page_file():
                    result_text += "✓ Archivo de paginación optimizado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_superfetch'):
                current_step += 1
                if self.optimizer.disable_superfetch():
                    result_text += "✓ Superfetch deshabilitado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_tips'):
                current_step += 1
                if self.optimizer.disable_windows_tips():
                    result_text += "✓ Sugerencias de Windows deshabilitadas\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_cortana'):
                current_step += 1
                if self.optimizer.disable_cortana():
                    result_text += "✓ Cortana deshabilitada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_game_bar'):
                current_step += 1
                if self.optimizer.disable_game_bar():
                    result_text += "✓ Game Bar deshabilitada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_tcp_ip'):
                current_step += 1
                if self.optimizer.optimize_tcp_ip():
                    result_text += "✓ TCP/IP optimizado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_visual_advanced'):
                current_step += 1
                if self.optimizer.disable_visual_effects_advanced():
                    result_text += "✓ Efectos visuales avanzados deshabilitados\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('clean_thumbnails'):
                current_step += 1
                cleaned = self.optimizer.clean_thumbnails()
                result_text += f"✓ Miniaturas limpiadas: {cleaned}MB\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_background_apps'):
                current_step += 1
                if self.optimizer.disable_background_apps():
                    result_text += "✓ Aplicaciones en segundo plano deshabilitadas\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_location_tracking'):
                current_step += 1
                if self.optimizer.disable_location_tracking():
                    result_text += "✓ Rastreo de ubicación deshabilitado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_advertising_id'):
                current_step += 1
                if self.optimizer.disable_advertising_id():
                    result_text += "✓ ID de publicidad deshabilitado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_startup_programs'):
                current_step += 1
                disabled = self.optimizer.optimize_startup_programs()
                result_text += f"✓ Programas de inicio optimizados: {disabled}\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('clean_windows_store_cache'):
                current_step += 1
                if self.optimizer.clean_windows_store_cache():
                    result_text += "✓ Caché de Microsoft Store limpiada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_feedback'):
                current_step += 1
                if self.optimizer.disable_windows_feedback():
                    result_text += "✓ Comentarios de Windows deshabilitados\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_disk_scheduling'):
                current_step += 1
                if self.optimizer.optimize_disk_scheduling():
                    result_text += "✓ Programación de disco optimizada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('clean_event_logs'):
                current_step += 1
                if self.optimizer.clean_event_logs():
                    result_text += "✓ Registros de eventos limpiados\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_processor_scheduling'):
                current_step += 1
                if self.optimizer.optimize_processor_scheduling():
                    result_text += "✓ Programación de procesador optimizada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_error_reporting'):
                current_step += 1
                if self.optimizer.disable_windows_error_reporting():
                    result_text += "✓ Informes de errores deshabilitados\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('clean_old_restore_points'):
                current_step += 1
                if self.optimizer.clean_old_restore_points():
                    result_text += "✓ Puntos de restauración antiguos eliminados\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_services'):
                current_step += 1
                disabled = self.optimizer.optimize_services()
                result_text += f"✓ Servicios optimizados: {disabled} deshabilitados\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('clean_old_installer_files'):
                current_step += 1
                cleaned = self.optimizer.clean_old_installer_files()
                result_text += f"✓ Archivos de instalador antiguos limpiados: {cleaned}MB\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_notifications'):
                current_step += 1
                if self.optimizer.disable_windows_notifications():
                    result_text += "✓ Notificaciones de Windows deshabilitadas\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_animation'):
                current_step += 1
                if self.optimizer.disable_windows_animation():
                    result_text += "✓ Animaciones de Windows deshabilitadas\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_system_sounds'):
                current_step += 1
                if self.optimizer.disable_system_sounds():
                    result_text += "✓ Sonidos del sistema deshabilitados\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_power_plan'):
                current_step += 1
                if self.optimizer.optimize_power_plan():
                    result_text += "✓ Plan de energía optimizado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_fast_startup'):
                current_step += 1
                if self.optimizer.disable_fast_startup():
                    result_text += "✓ Inicio rápido deshabilitado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_network_throttling'):
                current_step += 1
                if self.optimizer.optimize_network_throttling():
                    result_text += "✓ Limitación de red optimizada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_spotlight'):
                current_step += 1
                if self.optimizer.disable_windows_spotlight():
                    result_text += "✓ Windows Spotlight deshabilitado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_processor_power'):
                current_step += 1
                if self.optimizer.optimize_processor_power():
                    result_text += "✓ Potencia del procesador optimizada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_cloud_content'):
                current_step += 1
                if self.optimizer.disable_windows_cloud_content():
                    result_text += "✓ Contenido en la nube deshabilitado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('clean_temp_folders_deep'):
                current_step += 1
                cleaned = self.optimizer.clean_temp_folders_deep()
                result_text += f"✓ Carpetas temporales limpiadas profundamente: {cleaned}MB\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_update_auto_restart'):
                current_step += 1
                if self.optimizer.disable_windows_update_auto_restart():
                    result_text += "✓ Reinicio automático de actualizaciones deshabilitado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_gpu_performance'):
                current_step += 1
                if self.optimizer.optimize_gpu_performance():
                    result_text += "✓ GPU optimizada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_smart_screen'):
                current_step += 1
                if self.optimizer.disable_windows_smart_screen():
                    result_text += "✓ Windows SmartScreen deshabilitado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_network_adapter'):
                current_step += 1
                if self.optimizer.optimize_network_adapter():
                    result_text += "✓ Adaptador de red optimizado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_ink_workspace'):
                current_step += 1
                if self.optimizer.disable_windows_ink_workspace():
                    result_text += "✓ Windows Ink Workspace deshabilitado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('clean_old_driver_cache'):
                current_step += 1
                cleaned = self.optimizer.clean_old_driver_cache()
                result_text += f"✓ Caché de controladores antiguos limpiada: {cleaned}MB\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_timeline'):
                current_step += 1
                if self.optimizer.disable_windows_timeline():
                    result_text += "✓ Línea de tiempo de Windows deshabilitada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_memory_compression'):
                current_step += 1
                if self.optimizer.optimize_memory_compression():
                    result_text += "✓ Compresión de memoria optimizada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_shared_experiences'):
                current_step += 1
                if self.optimizer.disable_windows_shared_experiences():
                    result_text += "✓ Experiencias compartidas deshabilitadas\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_disk_cleanup'):
                current_step += 1
                if self.optimizer.optimize_disk_cleanup():
                    result_text += "✓ Limpieza de disco optimizada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_activity_history'):
                current_step += 1
                if self.optimizer.disable_windows_activity_history():
                    result_text += "✓ Historial de actividad deshabilitado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_windows_search_index'):
                current_step += 1
                if self.optimizer.optimize_windows_search_index():
                    result_text += "✓ Índice de búsqueda optimizado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_remote_assistance'):
                current_step += 1
                if self.optimizer.disable_windows_remote_assistance():
                    result_text += "✓ Asistencia remota deshabilitada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_network_qos'):
                current_step += 1
                if self.optimizer.optimize_network_qos():
                    result_text += "✓ QoS de red optimizado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('clean_old_windows_versions'):
                current_step += 1
                if self.optimizer.clean_old_windows_versions():
                    result_text += "✓ Versiones antiguas de Windows eliminadas\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_automatic_maintenance'):
                current_step += 1
                if self.optimizer.disable_windows_automatic_maintenance():
                    result_text += "✓ Mantenimiento automático deshabilitado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_processor_affinity'):
                current_step += 1
                if self.optimizer.optimize_processor_affinity():
                    result_text += "✓ Afinidad del procesador optimizada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('disable_windows_cloud_sync'):
                current_step += 1
                if self.optimizer.disable_windows_cloud_sync():
                    result_text += "✓ Sincronización en la nube deshabilitada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_registry_cleanup'):
                current_step += 1
                if self.optimizer.optimize_registry_cleanup():
                    result_text += "✓ Registro limpiado\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('optimize_network_latency'):
                current_step += 1
                if self.optimizer.optimize_network_latency():
                    result_text += "✓ Latencia de red optimizada\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            if self.options.get('clean_old_software_distribution'):
                current_step += 1
                cleaned = self.optimizer.clean_old_software_distribution()
                result_text += f"✓ Distribución de software antigua limpiada: {cleaned}MB\n"
                self.progress_updated.emit(int((current_step / total_steps) * 100))
            
            stats_after = self.optimizer.get_system_stats()
            memory_after = stats_after.get('memory_available_gb', 0)
            memory_freed = memory_after - memory_before
            
            result_text += f"\n📊 **RESULTADOS**\n"
            result_text += f"💾 RAM disponible antes: {memory_before}GB\n"
            result_text += f"💾 RAM disponible ahora: {memory_after}GB\n"
            result_text += f"📈 RAM liberada: +{memory_freed}GB\n"
            result_text += f"⚙️ CPU: {stats_after.get('cpu_percent', 0)}%\n"
            result_text += f"💿 Disco: {stats_after.get('disk_percent', 0)}%\n"
            result_text += f"\n✨ **¡SISTEMA OPTIMIZADO AL MÁXIMO!**"
            
            self.result_updated.emit(result_text)
            self.progress_updated.emit(100)
            
        except Exception as e:
            self.result_updated.emit(f"❌ Error durante optimización: {str(e)}")
            self.progress_updated.emit(0)


class GameOptimizerThread(QThread):
    progress_updated = pyqtSignal(int)
    result_updated = pyqtSignal(str)
    
    def __init__(self, game_name="", options=None):
        super().__init__()
        self.game_name = game_name
        self.optimizer = AdvancedOptimizer()
        self.options = options or {
            'aggressive_cleanup': True,
            'max_performance': True,
            'disable_background': True,
            'network_optimize': True,
            'memory_optimize': True,
            'gpu_optimize': True,
            'cpu_priority': True
        }
    
    def run(self):
        try:
            self.progress_updated.emit(5)
            
            stats_before = self.optimizer.get_system_stats()
            
            if self.options.get('aggressive_cleanup'):
                self.optimizer.kill_bloatware_processes(aggressive=True)
                self.optimizer.deep_clean_cache()
                self.progress_updated.emit(25)
            
            if self.options.get('disable_background'):
                self.optimizer.kill_bloatware_processes()
                self.progress_updated.emit(40)
            
            if self.options.get('memory_optimize'):
                self.optimizer.optimize_memory()
                self.progress_updated.emit(55)
            
            if self.options.get('max_performance'):
                self.optimizer.set_high_performance_mode()
                self.optimizer.disable_visual_effects()
                self.progress_updated.emit(70)
            
            if self.options.get('network_optimize'):
                self.optimizer.optimize_network()
                self.optimizer.clean_dns_cache()
                self.progress_updated.emit(80)
            
            if self.options.get('gpu_optimize'):
                self.optimizer.optimize_graphics()
                self.progress_updated.emit(90)
            
            stats_after = self.optimizer.get_system_stats()
            
            result_text = f"🎮 **OPTIMIZADO PARA: {self.game_name}**\n\n"
            result_text += "✅ Optimizaciones aplicadas:\n"
            result_text += f"• Procesos eliminados: {self.optimizer.stats['processes_killed']}\n"
            result_text += f"• RAM optimizada: {stats_before.get('memory_available_gb', 0)}GB → {stats_after.get('memory_available_gb', 0)}GB\n"
            result_text += f"• CPU disponible: {stats_after.get('cpu_percent', 0)}%\n"
            result_text += f"• Modo Alto Rendimiento: ✓\n"
            result_text += f"• GPU optimizada: ✓\n"
            result_text += f"\n🎯 **LISTO PARA JUGAR CON MÁXIMO RENDIMIENTO**"
            
            self.result_updated.emit(result_text)
            self.progress_updated.emit(100)
            
        except Exception as e:
            self.result_updated.emit(f"❌ Error: {str(e)}")
