import random
import math
import time
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import QTimer, Qt, QPoint
from PyQt6.QtGui import QColor, QPainter, QBrush, QPen


class Particle:
    def __init__(self, x, y, vx, vy, color, size, lifetime, is_snowflake=False):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.size = size
        self.lifetime = lifetime
        self.age = 0
        self.gravity = 0.05
        self.is_snowflake = is_snowflake
        self.rotation = random.uniform(0, 360)
        self.rotation_speed = random.uniform(1.5, 3.5)
        self.horizontal_drift = random.uniform(-0.15, 0.15)
        self.drift_cycle = random.uniform(0, 2 * math.pi)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        if not self.is_snowflake:
            self.vy += self.gravity
        else:
            self.vy = min(self.vy + 0.01, 1.2)
            self.drift_cycle += 0.02
            self.vx = math.sin(self.drift_cycle) * 0.15
            self.rotation += self.rotation_speed
        self.age += 1

    def is_alive(self):
        return self.age < self.lifetime

    def get_alpha(self):
        return int(255 * (1 - self.age / self.lifetime))


class AtomNode:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.vx = random.uniform(-0.8, 0.8)
        self.vy = random.uniform(-0.8, 0.8)
        self.size = random.randint(2, 4)
        self.color = QColor(0, 255, 136, 40)  # Muy sutil de fondo
        self.pulse = random.uniform(0, math.pi * 2)
        self.pulse_speed = random.uniform(0.02, 0.05)
        
    def update(self):
        # Movimiento continuo con rebote en los bordes
        self.x += self.vx
        self.y += self.vy
        
        # Rebote en los bordes
        if self.x < 0 or self.x > self.width:
            self.vx = -self.vx
            self.x = max(0, min(self.width, self.x))
        if self.y < 0 or self.y > self.height:
            self.vy = -self.vy
            self.y = max(0, min(self.height, self.y))
        
        # Actualizar pulso
        self.pulse += self.pulse_speed
        if self.pulse > math.pi * 2:
            self.pulse = 0
    
    def get_position(self):
        return (self.x, self.y)
    
    def get_pulse_size(self):
        return self.size + math.sin(self.pulse) * 0.5


class TrailAtom:
    """Átomo que forma parte de la línea seguidora del ratón"""
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.target_x = x
        self.target_y = y
        self.size = 3
        self.color = QColor(0, 255, 136, 200)
    
    def update(self, target_x, target_y):
        """Actualizar posición con atracción suave hacia el objetivo"""
        dx = target_x - self.x
        dy = target_y - self.y
        distance = math.sqrt(dx * dx + dy * dy)
        
        if distance > 0:
            self.x += dx * 0.25
            self.y += dy * 0.25
    
    def get_position(self):
        return (self.x, self.y)


class AtomConnection:
    def __init__(self, atom1, atom2):
        self.atom1 = atom1
        self.atom2 = atom2
        self.distance = self.calculate_distance()
        
    def calculate_distance(self):
        dx = self.atom1.x - self.atom2.x
        dy = self.atom1.y - self.atom2.y
        return math.sqrt(dx * dx + dy * dy)
    
    def update(self):
        self.distance = self.calculate_distance()
    
    def get_alpha(self, max_distance=150):
        # Opacidad basada en la distancia (más cerca = más visible)
        if self.distance > max_distance:
            return 0
        # Opacidad máxima cuando están muy cerca, disminuye con la distancia
        alpha = int(30 * (1 - self.distance / max_distance))
        return max(0, min(30, alpha))


class BackgroundParticles(QWidget):
    def __init__(self):
        super().__init__()
        self.particles = []
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_particles)
        self.timer.start(16)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.start_time = None
        self.snow_duration = 5000  # 5 segundos en milisegundos
        self.snow_active = True
        self.spawn_background_particles()
        
        # Timer para detener la nieve después de 5 segundos
        self.stop_timer = QTimer()
        self.stop_timer.setSingleShot(True)
        self.stop_timer.timeout.connect(self.stop_snow)
        self.stop_timer.start(self.snow_duration)
        
        # Sistema de átomos flotantes
        self.atom_nodes = []
        self.atom_connections = []
        self.connection_distance = 150  # Distancia máxima para conectar átomos
        self.atoms_active = False
        
        # Timer para nieve ocasional después de que termina la nieve principal
        self.occasional_snow_timer = QTimer()
        self.occasional_snow_timer.timeout.connect(self.spawn_occasional_snowflakes)
        self.occasional_snow_active = False
        
        # Sistema de trail de átomos que sigue al ratón
        self.trail_atoms = []
        self.mouse_pos = QPoint(450, 400)
        self.trail_length = 12
        self.create_trail_atoms()
        
        self.setMouseTracking(True)

    def spawn_background_particles(self):
        w = max(self.width(), 900)
        h = max(self.height(), 800)
        for _ in range(50):
            x = random.randint(0, w)
            y = random.randint(-100, h)
            vx = random.uniform(-0.08, 0.08)
            vy = random.uniform(0.5, 0.8)
            color = QColor(200, 220, 255, 180)
            size = random.randint(4, 10)
            lifetime = random.randint(300, 600)
            self.particles.append(Particle(x, y, vx, vy, color, size, lifetime, is_snowflake=True))

    def create_effect(self, x, y, count=30, color=None):
        if color is None:
            color = QColor(100, 200, 255)
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(1, 3)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed - 1
            size = random.randint(2, 6)
            lifetime = random.randint(30, 60)
            self.particles.append(Particle(x, y, vx, vy, color, size, lifetime))

    def update_particles(self):
        w = max(self.width(), 900)
        h = max(self.height(), 800)
        
        for particle in self.particles[:]:
            particle.update()
            # Resetear partículas que salen de la pantalla solo si la nieve está activa
            if particle.y > h + 50:
                if self.snow_active:
                    particle.y = random.randint(-100, -50)
                    particle.x = random.randint(0, w)
                else:
                    # Si la nieve está inactiva, eliminar la partícula
                    self.particles.remove(particle)
                    continue
            if particle.x < -50 or particle.x > w + 50:
                if self.snow_active:
                    particle.x = random.randint(0, w)
                else:
                    self.particles.remove(particle)
                    continue
            if not particle.is_alive():
                self.particles.remove(particle)

        # Mantener siempre entre 50-60 copos de nieve solo si la nieve está activa
        if self.snow_active and len(self.particles) < 50:
            for _ in range(random.randint(2, 4)):
                x = random.randint(0, w)
                y = random.randint(-100, -50)
                vx = random.uniform(-0.08, 0.08)
                vy = random.uniform(0.5, 0.8)
                color = QColor(200, 220, 255, 180)
                size = random.randint(4, 10)
                lifetime = random.randint(300, 600)
                self.particles.append(Particle(x, y, vx, vy, color, size, lifetime, is_snowflake=True))
        
        # Actualizar átomos flotantes
        if self.atoms_active:
            # Actualizar posición de todos los átomos
            for atom in self.atom_nodes:
                atom.update()
            
            # Actualizar conexiones dinámicas
            self.atom_connections = []
            for i, atom1 in enumerate(self.atom_nodes):
                for atom2 in self.atom_nodes[i+1:]:
                    dx = atom1.x - atom2.x
                    dy = atom1.y - atom2.y
                    distance = math.sqrt(dx * dx + dy * dy)
                    
                    # Si están dentro del rango de conexión, crear conexión
                    if distance < self.connection_distance:
                        connection = AtomConnection(atom1, atom2)
                        self.atom_connections.append(connection)
        
        # Actualizar trail de átomos que sigue al ratón
        if self.trail_atoms:
            self.trail_atoms[0].update(self.mouse_pos.x(), self.mouse_pos.y())
            for i in range(1, len(self.trail_atoms)):
                prev_atom = self.trail_atoms[i - 1]
                prev_x, prev_y = prev_atom.get_position()
                self.trail_atoms[i].update(prev_x, prev_y)

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)

        # Dibujar copos de nieve
        for particle in self.particles:
            painter.save()
            color = QColor(particle.color)
            alpha = min(255, particle.get_alpha())
            color.setAlpha(alpha)
            
            if particle.is_snowflake:
                painter.translate(particle.x, particle.y)
                painter.rotate(particle.rotation)
                self.draw_snowflake(painter, particle.size, color)
            else:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QBrush(color))
                painter.drawEllipse(int(particle.x), int(particle.y), particle.size, particle.size)
            
            painter.restore()
        
        # Dibujar átomos flotantes y sus conexiones
        if self.atoms_active:
            # Dibujar conexiones primero (más sutiles, de fondo)
            for connection in self.atom_connections:
                connection.update()
                alpha = connection.get_alpha(self.connection_distance)
                if alpha > 0:
                    # Color verde cian muy sutil
                    line_color = QColor(0, 255, 136, alpha)
                    pen = QPen(line_color)
                    pen.setWidth(1)
                    painter.setPen(pen)
                    x1, y1 = connection.atom1.get_position()
                    x2, y2 = connection.atom2.get_position()
                    painter.drawLine(int(x1), int(y1), int(x2), int(y2))
            
            # Dibujar átomos (muy sutiles)
            for atom in self.atom_nodes:
                x, y = atom.get_position()
                pulse_size = atom.get_pulse_size()
                
                # Color muy sutil con pulso
                pulse_alpha = int(40 + math.sin(atom.pulse) * 10)
                color = QColor(atom.color)
                color.setAlpha(pulse_alpha)
                
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QBrush(color))
                painter.drawEllipse(
                    int(x - pulse_size), int(y - pulse_size),
                    int(pulse_size * 2), int(pulse_size * 2)
                )
                
                # Núcleo más brillante pero aún sutil
                core_alpha = int(60 + math.sin(atom.pulse) * 15)
                core_color = QColor(0, 255, 136, core_alpha)
                painter.setBrush(QBrush(core_color))
                painter.drawEllipse(
                    int(x - pulse_size * 0.4), int(y - pulse_size * 0.4),
                    int(pulse_size * 0.8), int(pulse_size * 0.8)
                )
        


    def draw_snowflake(self, painter, size, color):
        pen = QPen(color)
        pen.setWidth(2)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        
        # Dibujar copo de nieve más detallado
        for i in range(6):
            painter.save()
            painter.rotate(i * 60)
            # Línea principal
            painter.drawLine(0, 0, 0, -int(size * 2))
            # Ramas laterales
            painter.drawLine(0, -int(size * 0.5), int(size * 0.6), -int(size * 1.2))
            painter.drawLine(0, -int(size * 0.5), -int(size * 0.6), -int(size * 1.2))
            # Ramas pequeñas
            painter.drawLine(0, -int(size * 1.5), int(size * 0.3), -int(size * 1.8))
            painter.drawLine(0, -int(size * 1.5), -int(size * 0.3), -int(size * 1.8))
            painter.restore()
        
        # Centro del copo
        painter.setBrush(QBrush(color))
        painter.drawEllipse(-int(size * 0.3), -int(size * 0.3), int(size * 0.6), int(size * 0.6))
    
    def stop_snow(self):
        """Detener la generación de nuevos copos de nieve y activar átomos flotantes"""
        self.snow_active = False
        # Iniciar nieve ocasional
        self.occasional_snow_active = True
        self.schedule_occasional_snow()
        # Esperar un momento antes de activar los átomos
        QTimer.singleShot(500, self.create_floating_atoms)
    
    def schedule_occasional_snow(self):
        """Programar el siguiente evento de nieve ocasional"""
        if self.occasional_snow_active:
            interval = random.randint(3000, 8000)
            self.occasional_snow_timer.start(interval)
    
    def spawn_occasional_snowflakes(self):
        """Generar unos pocos copos de nieve ocasionalmente"""
        if not self.occasional_snow_active:
            return
        
        w = max(self.width(), 900)
        h = max(self.height(), 800)
        
        for _ in range(random.randint(2, 5)):
            x = random.randint(0, w)
            y = random.randint(-100, -50)
            vx = random.uniform(-0.08, 0.08)
            vy = random.uniform(0.5, 0.8)
            color = QColor(200, 220, 255, 180)
            size = random.randint(4, 10)
            lifetime = random.randint(300, 600)
            self.particles.append(Particle(x, y, vx, vy, color, size, lifetime, is_snowflake=True))
        
        self.schedule_occasional_snow()
    
    def create_trail_atoms(self):
        """Crear la línea de átomos seguidores"""
        self.trail_atoms = []
        for i in range(self.trail_length):
            atom = TrailAtom(self.mouse_pos.x(), self.mouse_pos.y())
            self.trail_atoms.append(atom)
    
    def mouseMoveEvent(self, event):
        """Actualizar posición del ratón"""
        self.mouse_pos = event.pos()
        super().mouseMoveEvent(event)
    
    def create_floating_atoms(self):
        """Crear átomos flotantes que se mueven y se conectan dinámicamente"""
        w = max(self.width(), 900)
        h = max(self.height(), 800)
        
        # Crear átomos distribuidos por toda la pantalla
        num_atoms = 30
        for _ in range(num_atoms):
            x = random.randint(50, w - 50)
            y = random.randint(50, h - 50)
            atom = AtomNode(x, y, w, h)
            self.atom_nodes.append(atom)
        
        self.atoms_active = True
    
    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Asegurar que hay suficientes partículas cuando cambia el tamaño (solo si está activa)
        if event.size().width() > 0 and event.size().height() > 0:
            if self.snow_active and len(self.particles) < 50:
                self.spawn_background_particles()
            
            # Actualizar dimensiones de los átomos cuando cambia el tamaño
            if self.atoms_active:
                w = event.size().width()
                h = event.size().height()
                for atom in self.atom_nodes:
                    atom.width = w
                    atom.height = h
                    # Asegurar que los átomos no salgan de los límites
                    atom.x = max(0, min(w, atom.x))
                    atom.y = max(0, min(h, atom.y))
