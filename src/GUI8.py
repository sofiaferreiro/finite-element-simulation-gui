import subprocess
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QPushButton, QLabel,
                             QVBoxLayout, QHBoxLayout, QLineEdit, QTableWidget, 
                             QTableWidgetItem, QMessageBox, QFileDialog, QTabWidget, 
                             QHeaderView, QSplitter, QDialog, QListWidget, QDialogButtonBox,
                             QGroupBox, QComboBox, QTextEdit, QCheckBox, QScrollArea)
from PyQt6.QtCore import Qt, QThread, pyqtSignal 
import json
import sys
import csv
import numpy as np
from meshes_utils import GenerateMesh


class FreeFEMWorker(QThread):
    # Señales para comunicar mensajes y finalización al hilo principal
    message = pyqtSignal(str)
    finished = pyqtSignal(bool)
    
    def __init__(self, edp_file_path):
        super().__init__()
        self.edp_file_path = edp_file_path  # Ruta del archivo .edp a ejecutar
    
    def run(self):
        try:
            self.message.emit(f"Iniciando ejecución de FreeFEM: {self.edp_file_path}")
            
            # Verifica si el archivo .edp existe
            if not os.path.exists(self.edp_file_path):
                self.message.emit(f"ERROR: El archivo {self.edp_file_path} no existe")
                self.finished.emit(False)
                return
            
            # Posibles ubicaciones/nombres del ejecutable de FreeFEM++
            freefem_commands = [
                "FreeFem++",
                "freefem++", 
                "ff-mpirun",
                "C:\\Program Files\\FreeFEM\\bin\\FreeFem++.exe",
                "C:\\FreeFEM\\bin\\FreeFem++.exe",
                "/usr/local/bin/FreeFem++",
                "/usr/bin/FreeFem++",
                "/opt/FreeFem++/bin/FreeFem++"
            ]
            
            # Buscar el ejecutable disponible
            freefem_executable = None
            for cmd in freefem_commands:
                if self.check_command_exists(cmd):
                    freefem_executable = cmd
                    break
            
            if not freefem_executable:
                self.message.emit("ERROR: No se encontró FreeFem++ instalado")
                self.message.emit("Por favor, asegúrate de que FreeFEM está instalado y en el PATH")
                self.finished.emit(False)
                return
            
            # Confirmar ejecutable encontrado
            self.message.emit(f"FreeFem++ encontrado: {freefem_executable}")
            self.message.emit(f"Ejecutando archivo: {os.path.basename(self.edp_file_path)}")
            
            # Construcción del comando a ejecutar
            cmd = [freefem_executable, self.edp_file_path]
            
            self.message.emit(f"Comando: {' '.join(cmd)}")
            self.message.emit("-" * 50)
            
            # Ejecutar proceso
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                universal_newlines=True,
                cwd=os.path.dirname(self.edp_file_path)  # Ejecuta en el directorio del archivo
            )
            
            # Función auxiliar para leer salidas en tiempo real
            def read_output(stream, output_type):
                for line in iter(stream.readline, ''):
                    if line.strip():
                        if output_type == "stderr":
                            self.message.emit(f"❌ ERROR: {line.strip()}")
                        else:
                            self.message.emit(line.strip())
                stream.close()
            
            # Hilos que leen stdout y stderr simultáneamente
            import threading
            stdout_thread = threading.Thread(target=read_output, args=(process.stdout, "stdout"))
            stderr_thread = threading.Thread(target=read_output, args=(process.stderr, "stderr"))
            
            stdout_thread.start()
            stderr_thread.start()
            
            # Espera a que termine el proceso y la lectura de salidas
            return_code = process.wait()
            stdout_thread.join()
            stderr_thread.join()
            
            self.message.emit("-" * 50)
            
            # Verificar estado final del proceso
            if return_code == 0:
                self.message.emit("✅ Ejecución completada exitosamente")
                self.message.emit(f"📊 Resultados guardados en: {os.path.dirname(self.edp_file_path)}")
                self.finished.emit(True)
            else:
                self.message.emit(f"❌ Ejecución fallida con código: {return_code}")
                self.finished.emit(False)
                
        except Exception as e:
            # Manejo de errores inesperados
            self.message.emit(f"💥 ERROR inesperado: {str(e)}")
            self.finished.emit(False)
    
    def check_command_exists(self, cmd):
        """Verifica si un comando/ruta existe en el sistema"""
        try:
            # Si es ruta absoluta, comprobar existencia del archivo
            if os.path.isabs(cmd):
                return os.path.exists(cmd)
            
            # Si es comando, comprobar si está en el PATH
            if os.name == 'nt':  # Windows
                result = subprocess.run(['where', cmd], capture_output=True, text=True)
            else:  # Linux/Mac
                result = subprocess.run(['which', cmd], capture_output=True, text=True)
            
            return result.returncode == 0
        except:
            return False


class MaterialSelectionDialog(QDialog):
    """Diálogo para seleccionar un material de una lista"""
    def __init__(self, materials_data, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select Material")
        self.materials_data = materials_data
        self.selected_material = None
        
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Select a material:"))
        
        # Lista con los materiales disponibles
        self.materials_list = QListWidget()
        for material in materials_data:
            self.materials_list.addItem(material['material'])
        layout.addWidget(self.materials_list)
        
        # Botones de aceptar/cancelar
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | 
                                     QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept_selection)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def accept_selection(self):
        # Confirmar material seleccionado
        if self.materials_list.currentRow() >= 0:
            self.selected_material = self.materials_data[self.materials_list.currentRow()]
            super().accept()
        else:
            QMessageBox.warning(self, "Error", "Please select a material")


class TableManager:
    """Utilidades para crear y manejar tablas"""
    @staticmethod
    def create_table(headers):
        table = QTableWidget()
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        return table

    @staticmethod
    def add_row(table):
        # Agregar fila vacía a la tabla
        row = table.rowCount()
        table.insertRow(row)
        for col in range(table.columnCount()):
            table.setItem(row, col, QTableWidgetItem(""))

    @staticmethod
    def get_data(table):
        """Extrae datos de una tabla y los convierte a lista de dicts"""
        data = []
        col_count = table.columnCount()
        for row in range(table.rowCount()):
            if col_count == 1:
                # Solo un valor
                value_item = table.item(row, 0)
                if value_item and value_item.text():
                    try:
                        data.append({"value": float(value_item.text())})
                    except ValueError:
                        continue
            elif col_count >= 2:
                # Primer col = temperatura, segunda col = valor
                temp_item = table.item(row, 0)
                value_item = table.item(row, 1)
                if temp_item and value_item and temp_item.text() and value_item.text():
                    try:
                        data.append({
                            "temperature": float(temp_item.text()),
                            "value": float(value_item.text())
                        })
                    except ValueError:
                        continue
        return data

    @staticmethod
    def load_data(table, data, has_temperature=True):
        """Carga datos en la tabla desde una lista de dicts"""
        table.setRowCount(0)
        for point in data:
            row = table.rowCount()
            table.insertRow(row)
            if has_temperature:
                table.setItem(row, 0, QTableWidgetItem(str(point.get('temperature', 0.0))))
                table.setItem(row, 1, QTableWidgetItem(str(point['value'])))
            else:
                table.setItem(row, 0, QTableWidgetItem(str(point['value'])))


class GeometrySection(QWidget):
    """Sección de interfaz para definir una geometría"""
    def __init__(self, geometry_name, is_th1=False):
        super().__init__()
        self.geometry_name = geometry_name
        self.is_th1 = is_th1  # True si es geometría superior (Th1)
        self.dimensions = []
        self.h_values = []
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        
        # Entradas de dimensiones
        input_layout = QHBoxLayout()
        input_layout.addWidget(QLabel("Length:"))
        self.length_input = QLineEdit("0.0")
        input_layout.addWidget(self.length_input)
        
        input_layout.addWidget(QLabel("Width:"))
        self.width_input = QLineEdit("0.0")
        input_layout.addWidget(self.width_input)
        
        input_layout.addWidget(QLabel("Height:"))
        self.height_input = QLineEdit("0.0")
        input_layout.addWidget(self.height_input)
        
        add_btn = QPushButton("Add", clicked=self.add_dimensions)
        input_layout.addWidget(add_btn)
        
        layout.addLayout(input_layout)
        
        # Tabla de dimensiones
        self.dimensions_table = QTableWidget()
        self.dimensions_table.setColumnCount(3)
        self.dimensions_table.setHorizontalHeaderLabels(["Length", "Width", "Height"])
        self.dimensions_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.dimensions_table)
        
        # Grupo para valores de mallado (h)
        h_group = QGroupBox("Mesh Sizes (h values)")
        h_layout = QVBoxLayout()
        
        h_input_layout = QHBoxLayout()
        h_input_layout.addWidget(QLabel("Add h value:"))
        self.h_input = QLineEdit("0.0")
        h_input_layout.addWidget(self.h_input)
        
        add_h_btn = QPushButton("Add h", clicked=self.add_h_value)
        h_input_layout.addWidget(add_h_btn)
        h_layout.addLayout(h_input_layout)
        
        # Tabla de valores h
        self.h_table = QTableWidget()
        self.h_table.setColumnCount(1)
        self.h_table.setHorizontalHeaderLabels(["h values"])
        self.h_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        h_layout.addWidget(self.h_table)
        
        # Botones de gestión de valores h
        h_btn_layout = QHBoxLayout()
        h_btn_layout.addWidget(QPushButton("Remove h", clicked=self.remove_h_value))
        h_btn_layout.addWidget(QPushButton("Clear All", clicked=self.clear_h_values))
        h_layout.addLayout(h_btn_layout)
        
        h_group.setLayout(h_layout)
        layout.addWidget(h_group)
        
        # Campo extra solo para geometría Th1
        if self.is_th1:
            coupling_layout = QHBoxLayout()
            coupling_layout.addWidget(QLabel("Coupling Length:"))
            self.coupling_length = QLineEdit("0.25")
            coupling_layout.addWidget(self.coupling_length)
            layout.addLayout(coupling_layout)
        
        self.setLayout(layout)

    # Métodos para manejar dimensiones y h values
    def add_dimensions(self):
        try:
            length = float(self.length_input.text())
            width = float(self.width_input.text())
            height = float(self.height_input.text())
            
            self.dimensions.append({'length': length, 'width': width, 'height': height})
            self.update_table()
            
            self.length_input.clear()
            self.width_input.clear()
            self.height_input.clear()
            
        except ValueError:
            QMessageBox.warning(self, "Error", "Enter valid numbers")

    def add_h_value(self):
        try:
            h_val = float(self.h_input.text())
            self.h_values.append(h_val)
            row = self.h_table.rowCount()
            self.h_table.insertRow(row)
            self.h_table.setItem(row, 0, QTableWidgetItem(str(h_val)))
            self.h_input.clear()
        except ValueError:
            QMessageBox.warning(self, "Error", "Enter a valid number for h")

    def remove_h_value(self):
        current_row = self.h_table.currentRow()
        if current_row >= 0:
            self.h_values.pop(current_row)
            self.h_table.removeRow(current_row)

    def clear_h_values(self):
        self.h_values = []
        self.h_table.setRowCount(0)

    def update_table(self):
        """Actualizar la tabla de dimensiones"""
        self.dimensions_table.setRowCount(len(self.dimensions))
        for i, dim in enumerate(self.dimensions):
            self.dimensions_table.setItem(i, 0, QTableWidgetItem(str(dim['length'])))
            self.dimensions_table.setItem(i, 1, QTableWidgetItem(str(dim['width'])))
            self.dimensions_table.setItem(i, 2, QTableWidgetItem(str(dim['height'])))

    def validate_data(self):
        """Validar que la geometría tenga datos suficientes"""
        errors = []
        if not self.dimensions:
            errors.append("Add at least one set of dimensions")
        if not self.h_values:
            errors.append("Add at least one h value")
        if self.is_th1 and not self.coupling_length.text():
            errors.append("Coupling Length must be set")
        return errors

    def get_data(self):
        """Obtener datos de la geometría en formato dict"""
        if self.dimensions:
            initial = self.dimensions[-1]  # Usa última dimensión como inicial
        else:
            initial = {'length': 0.0, 'width': 0.0, 'height': 0.0}

        data = {
            'dimensions': self.dimensions,
            'initial_values': initial,
            'h_values': self.h_values
        }
        
        if self.is_th1:
            try:
                data['coupling_length'] = float(self.coupling_length.text())
            except ValueError:
                data['coupling_length'] = 0.25
        
        return data


class GeometryTab(QWidget):
    """Pestaña que agrupa geometrías y sus configuraciones"""
    def __init__(self, update_callback=None):
        super().__init__()
        self.geometries = {}
        self.update_callback = update_callback
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        # Geometría base (Th0)
        geo0_group = QGroupBox("Geometry 0 (Th0 - Base)")
        geo0_layout = QVBoxLayout()
        self.geometry_0 = GeometrySection("Geometry 0", is_th1=False)
        geo0_layout.addWidget(self.geometry_0)
        geo0_group.setLayout(geo0_layout)
        layout.addWidget(geo0_group)

        # Geometría superior (Th1)
        geo1_group = QGroupBox("Geometry 1 (Th1 - Top)")
        geo1_layout = QVBoxLayout()
        self.geometry_1 = GeometrySection("Geometry 1", is_th1=True)
        geo1_layout.addWidget(self.geometry_1)
        geo1_group.setLayout(geo1_layout)
        layout.addWidget(geo1_group)

        # Opciones de posicionamiento relativo
        position_group = QGroupBox("Relative Positioning")
        position_layout = QVBoxLayout()

        self.auto_position_checkbox = QCheckBox("Automatic Positioning (Th1 on top of Th0)")
        self.auto_position_checkbox.setChecked(True)
        position_layout.addWidget(self.auto_position_checkbox)

        manual_layout = QHBoxLayout()
        manual_layout.addWidget(QLabel("Manual X Position:"))
        self.manual_x = QLineEdit("0.0")
        manual_layout.addWidget(self.manual_x)

        manual_layout.addWidget(QLabel("Manual Y Position:"))
        self.manual_y = QLineEdit("0.0")
        manual_layout.addWidget(self.manual_y)

        manual_layout.addWidget(QLabel("Manual Z Position:"))
        self.manual_z = QLineEdit("0.0")
        manual_layout.addWidget(self.manual_z)

        position_layout.addLayout(manual_layout)
        position_group.setLayout(position_layout)
        layout.addWidget(position_group)

        # Botón para guardar geometrías
        save_btn = QPushButton("Save Geometries", clicked=self.save_geometries)
        layout.addWidget(save_btn)

        self.setLayout(layout)

    def save_geometries(self):
        """Validar y guardar geometrías"""
        errors_0 = self.geometry_0.validate_data()
        errors_1 = self.geometry_1.validate_data()
        
        all_errors = []
        if errors_0:
            all_errors.append(f"Geometry 0 errors:\n- " + "\n- ".join(errors_0))
        if errors_1:
            all_errors.append(f"Geometry 1 errors:\n- " + "\n- ".join(errors_1))
        if all_errors:
            QMessageBox.warning(self, "Validation Error", "\n\n".join(all_errors))
            return
        
        # Guardar datos
        self.geometries['geometry_0'] = self.geometry_0.get_data()
        self.geometries['geometry_1'] = self.geometry_1.get_data()
        
        # Posición relativa de Th1
        if self.auto_position_checkbox.isChecked():
            self.calculate_th1_position()
        else:
            try:
                x = float(self.manual_x.text())
                y = float(self.manual_y.text())
                z = float(self.manual_z.text())
                self.geometries['geometry_1']['position'] = [x, y, z]
            except ValueError:
                QMessageBox.warning(self, "Error", "Enter valid manual position values")
                return
        
        # Llamar callback de actualización si existe
        if self.update_callback:
            self.update_callback()
        QMessageBox.information(self, "Success", "Geometries saved!")

    def calculate_th1_position(self):
        """Cálculo automático de la posición de Th1 sobre Th0"""
        geo0 = self.geometries.get('geometry_0', {})
        geo1 = self.geometries.get('geometry_1', {})
        if not geo0 or not geo1:
            return
        
        LongTh0 = geo0['initial_values']['length']
        WideTh0 = geo0['initial_values']['width']
        ThickTh0 = geo0['initial_values']['height']
        
        LongTh1 = geo1['initial_values']['length']
        WideTh1 = geo1['initial_values']['width']
        ThickTh1 = geo1['initial_values']['height']
        
        CouplingThickness = geo1.get('coupling_length', 0.25)
        
        # Cálculo de offsets
        xpos = (LongTh0 - WideTh0)/2. - LongTh1 + WideTh1/2.
        ypos = 0.5 * (WideTh0 - WideTh1)
        zpos = ThickTh0 - ThickTh1
        
        # Guardar posición calculada
        self.geometries['geometry_1']['position'] = [xpos, ypos, zpos]
        
        self.manual_x.setText(f"{xpos:.3f}")
        self.manual_y.setText(f"{ypos:.3f}")
        self.manual_z.setText(f"{zpos:.3f}")

class MaterialsTab(QWidget):
    
    def __init__(self, update_callback=None):
        super().__init__()
        self.update_callback = update_callback   # Función callback para guardar material en la app principal
        self.additional_tables = {}              # Diccionario de parámetros extra dinámicos
        self.init_ui()                           # Construcción de la interfaz

    def init_ui(self):
        # Layout principal con scroll area
        main_layout = QVBoxLayout(self)
        
        # Scroll area para manejar contenido largo
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        
        # Nombre del material
        self.material_name = QLineEdit(placeholderText="Material Name")
        scroll_layout.addWidget(self.material_name)

        # Tablas obligatorias (conductividad y difusividad)
        self.conductivity_table = self.create_table_section(scroll_layout, "Thermal Conductivity", with_temp=True)
        self.diffusivity_table = self.create_table_section(scroll_layout, "Thermal Diffusivity", with_temp=True)

        # Sección para añadir parámetros adicionales
        param_group = QGroupBox("Additional Parameters")
        param_layout = QVBoxLayout()
        
        param_input_layout = QHBoxLayout()
        param_input_layout.addWidget(QLabel("Parameter Name:"))
        self.new_param_name = QLineEdit(placeholderText="Enter parameter name")
        param_input_layout.addWidget(self.new_param_name)
        
        self.temp_checkbox = QCheckBox("Has Temperature")
        self.temp_checkbox.setChecked(True)
        param_input_layout.addWidget(self.temp_checkbox)
        
        add_btn = QPushButton("Add Parameter", clicked=self.add_parameter)
        param_input_layout.addWidget(add_btn)
        
        param_layout.addLayout(param_input_layout)
        param_group.setLayout(param_layout)
        scroll_layout.addWidget(param_group)

        # Área donde se añadirán dinámicamente parámetros extra
        self.additional_params_widget = QWidget()
        self.additional_params_layout = QVBoxLayout(self.additional_params_widget)
        scroll_layout.addWidget(self.additional_params_widget)
        
        # Espaciador para empujar contenido hacia arriba
        scroll_layout.addStretch()
        
        scroll_area.setWidget(scroll_content)
        main_layout.addWidget(scroll_area)
        
        # Botón Save al final
        self.save_btn = QPushButton("Save", clicked=self.save_data)
        main_layout.addWidget(self.save_btn)

    def create_table_section(self, layout, title, with_temp=True):
        """Crea tabla estándar para parámetros (con temperatura opcional)"""
        group = QGroupBox(title)
        group_layout = QVBoxLayout()
        
        headers = ["Temperature", title] if with_temp else [title]
        table = QTableWidget()
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        group_layout.addWidget(table)

        # Botones para añadir/eliminar filas
        btn_layout = QHBoxLayout()
        btn_layout.addWidget(QPushButton(f"Add Row", clicked=lambda: self.add_row(table)))
        btn_layout.addWidget(QPushButton(f"Remove Row", clicked=lambda: table.removeRow(table.currentRow())))
        group_layout.addLayout(btn_layout)

        # Fila inicial
        self.add_row(table)
        
        group.setLayout(group_layout)
        layout.addWidget(group)
        return table

    @staticmethod
    def add_row(table):
        """Añade una fila vacía a una tabla"""
        row = table.rowCount()
        table.insertRow(row)
        for col in range(table.columnCount()):
            table.setItem(row, col, QTableWidgetItem(""))

    @staticmethod
    def get_data(table):
        """Obtiene datos numéricos de una tabla en forma de lista de diccionarios"""
        data = []
        for row in range(table.rowCount()):
            if table.columnCount() == 2:
                temp_item = table.item(row, 0)
                value_item = table.item(row, 1)
                if value_item and value_item.text():
                    try:
                        entry = {"value": float(value_item.text())}
                        if temp_item and temp_item.text():
                            entry["temperature"] = float(temp_item.text())
                        data.append(entry)
                    except ValueError:
                        continue
            else:  # solo valor
                value_item = table.item(row, 0)
                if value_item and value_item.text():
                    try:
                        data.append({"value": float(value_item.text())})
                    except ValueError:
                        continue
        return data

    def add_parameter(self):
        """Añade un parámetro extra como tabla dinámica"""
        param_name = self.new_param_name.text().strip()
        if not param_name:
            QMessageBox.warning(self, "Error", "Enter parameter name")
            return
        if param_name in self.additional_tables:
            QMessageBox.warning(self, "Error", "Parameter already exists")
            return
        
        # Crear tabla nueva y guardarla
        table = self.create_additional_table(param_name, self.temp_checkbox.isChecked())
        self.additional_tables[param_name] = table
        self.new_param_name.clear()
        self.temp_checkbox.setChecked(True)

    def create_additional_table(self, param_name, with_temp=True):
        """Crea tabla para un parámetro adicional"""
        group = QGroupBox(param_name)
        group_layout = QVBoxLayout()
        
        headers = ["Temperature", param_name] if with_temp else [param_name]
        table = QTableWidget()
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        group_layout.addWidget(table)

        # Botones de gestión de filas y eliminar el parámetro
        btn_layout = QHBoxLayout()
        btn_layout.addWidget(QPushButton(f"Add Row", clicked=lambda: self.add_row(table)))
        btn_layout.addWidget(QPushButton(f"Remove Row", clicked=lambda: table.removeRow(table.currentRow())))
        remove_param_btn = QPushButton("Remove Parameter", clicked=lambda: self.remove_parameter(param_name, group))
        btn_layout.addWidget(remove_param_btn)
        group_layout.addLayout(btn_layout)

        # Fila inicial
        self.add_row(table)
        
        group.setLayout(group_layout)
        self.additional_params_layout.addWidget(group)
        return table

    def remove_parameter(self, param_name, widget):
        """Elimina un parámetro adicional y su tabla"""
        if param_name in self.additional_tables:
            del self.additional_tables[param_name]
            widget.setParent(None)
            widget.deleteLater()

    def save_data(self):
        """Guarda todos los datos del material y los pasa al callback"""
        if not self.material_name.text():
            QMessageBox.warning(self, "Error", "Enter material name")
            return

        conductivity_data = self.get_data(self.conductivity_table)
        diffusivity_data = self.get_data(self.diffusivity_table)

        if not conductivity_data or not diffusivity_data:
            QMessageBox.warning(self, "Error", "Complete required parameters")
            return

        additional_data = {name: self.get_data(table) for name, table in self.additional_tables.items()}

        data = {
            "material": self.material_name.text(),
            "thermal_conductivity": conductivity_data,
            "thermal_diffusivity": diffusivity_data,
            "additional_parameters": additional_data
        }

        if self.update_callback:
            self.update_callback(data)  # Enviar material a MainWindow
            self.clear_fields()

    def clear_fields(self):
        """Limpia todos los campos y tablas"""
        self.material_name.clear()
        for table in [self.conductivity_table, self.diffusivity_table]:
            table.setRowCount(0)
            self.add_row(table)
        
        # Limpiar parámetros adicionales
        for param_name in list(self.additional_tables.keys()):
            widget = self.additional_tables[param_name].parent()
            if widget:
                widget.setParent(None)
                widget.deleteLater()
        self.additional_tables = {}


class SourceTab(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        # Campo para velocidad
        speed_layout = QHBoxLayout()
        speed_layout.addWidget(QLabel("Speed:"))
        self.speed_input = QLineEdit()
        self.speed_input.setPlaceholderText("Enter speed (default 0)")
        speed_layout.addWidget(self.speed_input)
        layout.addLayout(speed_layout)

        # Campo para número de pasos
        steps_layout = QHBoxLayout()
        steps_layout.addWidget(QLabel("Number of Steps:"))
        self.steps_input = QLineEdit()
        self.steps_input.setPlaceholderText("Enter steps (default 0)")
        steps_layout.addWidget(self.steps_input)
        layout.addLayout(steps_layout)

        self.setLayout(layout)

    def get_values(self):
        """Devuelve velocidad y pasos como números (con valores por defecto)"""
        try:
            speed_val = float(self.speed_input.text()) if self.speed_input.text() else 0
        except ValueError:
            speed_val = 0

        try:
            steps_val = int(self.steps_input.text()) if self.steps_input.text() else 0
        except ValueError:
            steps_val = 0

        return speed_val, steps_val


class MeshWorker(QThread):
    # Señales para comunicar mensajes y finalización al hilo principal
    message = pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self, geometries, selected_geometry):
        super().__init__()
        self.geometries =  geometries    # Diccionario con datos de geometrías
        self.selected_geometry = selected_geometry # Geometría a procesar ("0", "1" o ambas)

    def run(self):
        """Método principal del hilo: genera las mallas según geometría seleccionada"""
        import numpy as np
        try:
            # Procesar Geometry 0 si está seleccionada
            if self.selected_geometry in ["Geometry 0", "Both Geometries"]:
                geo_data = self.geometries.get('geometry_0', {})
                if geo_data:
                    self.process_geometry(geo_data, "Geometry_0", "Meshes/Th0/Th0")
                else:
                    self.message.emit("No hay datos para Geometry 0")
            # Procesar Geometry 1 si está seleccionada
            if self.selected_geometry in ["Geometry 1", "Both Geometries"]:
                geo_data = self.geometries.get('geometry_1', {})
                if geo_data:
                    position = np.array(geo_data.get('position', [0., 0., 0.]))
                    coupling = geo_data.get('coupling_length', 0.0)
                    self.process_geometry(geo_data, "Geometry_1", "Meshes/Th1/Th1", position, coupling)
                else:
                    self.message.emit("No hay datos para Geometry 1")

            self.message.emit("Generación de mallas completada exitosamente!")
        except Exception as e:
            self.message.emit(f"ERROR: {str(e)}")
        finally:
            self.finished.emit()

    def process_geometry(self, geo_data, geo_name, base_name, position=None, coupling=0.0):
        """Genera mallas para una geometría concreta"""
        import numpy as np
        from meshes_utils import GenerateMesh

        self.message.emit(f"Procesando {geo_name}...")
        # Dimensiones y valores de h
        dimensions_list = geo_data.get('dimensions', [])
        h_values = geo_data.get('h_values', [2.0, 1.0, 0.5, 0.25])
        
        # Verificación de datos
        if not dimensions_list or not h_values:
            self.message.emit(f"Sin datos completos para {geo_name}")
            return

        dim = dimensions_list[0]
        dimension = np.array([dim['length'], dim['width'], dim['height']])
        if position is None:
            position = np.array([0., 0., 0.])

        # Generar una malla por cada valor de h
        for i, h in enumerate(h_values):
            self.message.emit(f"Generando malla {i+1}/{len(h_values)} con h={h}")
            mesh_name = f"{base_name}_{i}.mesh"
            GenerateMesh(dimension=dimension, position=position, h=h, couplinglength=coupling, name=mesh_name)
            self.message.emit(f"Malla {mesh_name} generada")

class MainTab(QWidget):
    def __init__(self, data_list, geometry_tab, source_tab):
        super().__init__()
        self.data_list = data_list # lista de materiales
        self.geometry_tab = geometry_tab # objeto/pestaña que contiene geometrías
        self.source_tab = source_tab  # objeto/pestaña con parámetros (speed, steps)
        self.current_index = -1 
        self.gmsh_worker = None  # reservado para worker de generación de mallas
        self.freefem_worker = None  # worker para FreeFEM
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout()
        
        # Splitter principal
        splitter = QSplitter(Qt.Orientation.Vertical)
        
        # Panel superior (materiales y detalles)
        top_widget = QWidget()
        top_layout = QHBoxLayout(top_widget)
        
        # LEFT PANEL (Materiales)
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)

        left_layout.addWidget(QLabel("Select Geometry:"))
        self.geometry_combo = QComboBox()
        self.geometry_combo.addItems(["Geometry 0", "Geometry 1", "Both Geometries"])
        left_layout.addWidget(self.geometry_combo)
        
        self.h_combo = QComboBox()
        left_layout.addWidget(QLabel("Select h value:"))
        left_layout.addWidget(self.h_combo)
        self.geometry_combo.currentIndexChanged.connect(self.update_geometry_info)


        left_layout.addWidget(QLabel("Saved Materials:"))
        self.materials_list = QTableWidget()
        self.materials_list.setColumnCount(1)
        self.materials_list.setHorizontalHeaderLabels(["Material"])
        self.materials_list.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.materials_list.itemSelectionChanged.connect(self.show_details)
        left_layout.addWidget(self.materials_list)

        # Botones materiales
        btn_layout = QHBoxLayout()
        btn_layout.addWidget(QPushButton("Delete", clicked=self.delete_material))
        btn_layout.addWidget(QPushButton("Save", clicked=self.save_file))
        btn_layout.addWidget(QPushButton("Load", clicked=self.load_file))
        left_layout.addLayout(btn_layout)

        # Botón generar archivo de entrada
        self.input_btn = QPushButton("Generate Input File", clicked=self.generate_input_file)
        left_layout.addWidget(self.input_btn)

        # Botón generar mallas
        self.generate_btn = QPushButton("Generate Meshes")
        self.generate_btn.clicked.connect(self.generate_meshes)
        left_layout.addWidget(self.generate_btn)

        # Botón para ejecutar FreeFEM
        self.freefem_btn = QPushButton("Run FreeFEM Simulation")
        self.freefem_btn.clicked.connect(self.run_freefem_simulation)
        left_layout.addWidget(self.freefem_btn)

        top_layout.addWidget(left_widget)

        # RIGHT PANEL (Detalles del material)
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.addWidget(QLabel("Material Details"))

        self.details_table = QTableWidget()
        self.details_table.setColumnCount(3)
        self.details_table.setHorizontalHeaderLabels(["Parameter", "Temperature", "Value"])
        self.details_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        right_layout.addWidget(self.details_table)

        # Información de geometría
        right_layout.addWidget(QLabel("Geometry Information:"))
        self.geometry_info = QTextEdit()
        self.geometry_info.setReadOnly(True)
        self.geometry_info.setMaximumHeight(100)
        right_layout.addWidget(self.geometry_info)

        top_layout.addWidget(right_widget)
        top_layout.setStretch(0, 1)
        top_layout.setStretch(1, 2)
        
        splitter.addWidget(top_widget)

        # Panel inferior (Consola de generación de mallas y FreeFEM)
        bottom_widget = QWidget()
        bottom_layout = QVBoxLayout(bottom_widget)
        
        # Grupo de consola unificada
        console_group = QGroupBox("Execution Console")
        console_layout = QVBoxLayout()
        
        # Pestañas para diferentes tipos de ejecución
        self.console_tabs = QTabWidget()
        
        # Pestaña para generación de mallas
        mesh_tab = QWidget()
        mesh_tab_layout = QVBoxLayout()
        
        mesh_control_layout = QHBoxLayout()
        self.generate_btn_main = QPushButton("Generate Meshes")
        self.generate_btn_main.clicked.connect(self.generate_meshes)
        self.mesh_stop_btn = QPushButton("Stop Mesh Generation")
        self.mesh_stop_btn.clicked.connect(self.stop_mesh_generation)
        self.mesh_stop_btn.setEnabled(False)
        
        mesh_control_layout.addWidget(self.generate_btn_main)
        mesh_control_layout.addWidget(self.mesh_stop_btn)
        mesh_control_layout.addStretch()
        
        mesh_tab_layout.addLayout(mesh_control_layout)
        
        self.mesh_console = QTextEdit()
        self.mesh_console.setReadOnly(True)
        self.mesh_console.setMaximumHeight(200)
        mesh_tab_layout.addWidget(self.mesh_console)
        
        mesh_tab.setLayout(mesh_tab_layout)
        self.console_tabs.addTab(mesh_tab, "Mesh Generation")
        
        # Pestaña para FreeFEM
        freefem_tab = QWidget()
        freefem_tab_layout = QVBoxLayout()
        
        freefem_control_layout = QHBoxLayout()
        self.freefem_run_btn = QPushButton("Run FreeFEM")
        self.freefem_run_btn.clicked.connect(self.run_freefem_simulation)
        self.freefem_stop_btn = QPushButton("Stop FreeFEM")
        self.freefem_stop_btn.clicked.connect(self.stop_freefem_simulation)
        self.freefem_stop_btn.setEnabled(False)
        
        freefem_control_layout.addWidget(self.freefem_run_btn)
        freefem_control_layout.addWidget(self.freefem_stop_btn)
        freefem_control_layout.addStretch()
        
        freefem_tab_layout.addLayout(freefem_control_layout)
        
        self.freefem_console = QTextEdit()
        self.freefem_console.setReadOnly(True)
        self.freefem_console.setMaximumHeight(200)
        freefem_tab_layout.addWidget(self.freefem_console)
        
        freefem_tab.setLayout(freefem_tab_layout)
        self.console_tabs.addTab(freefem_tab, "FreeFEM Simulation")
        
        console_layout.addWidget(self.console_tabs)
        console_group.setLayout(console_layout)
        bottom_layout.addWidget(console_group)
        
        splitter.addWidget(bottom_widget)
        splitter.setSizes([400, 200])
        
        main_layout.addWidget(splitter)
        self.setLayout(main_layout)

        self.geometry_combo.currentTextChanged.connect(self.update_geometry_info)

    def run_freefem_simulation(self):
        edp_file_path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar archivo .edp", "", "EDP Files (*.edp)"
        )
        
        if not edp_file_path:
            return
        
        edp_file_path = os.path.abspath(edp_file_path)
    
        # Verificar que el archivo InputExample.idp existe
        input_example_path = os.path.join(os.path.dirname(edp_file_path), "InputExample.idp")
        if not os.path.exists(input_example_path):
            self.freefem_console.append("⚠️ Advertencia: InputExample.idp no encontrado")
            self.freefem_console.append("💡 Asegúrate de generar primero el archivo InputExample.idp")
    
        self.freefem_console.clear()
        self.freefem_console.append(f"🎯 Preparando ejecución de FreeFEM...")
        self.freefem_console.append(f"📄 Archivo EDP: {os.path.basename(edp_file_path)}")
        self.freefem_console.append(f"📁 Directorio: {os.path.dirname(edp_file_path)}")
    
        # Deshabilitar botones durante la ejecución
        self.freefem_btn.setEnabled(False)
        self.freefem_run_btn.setEnabled(False)
        self.freefem_stop_btn.setEnabled(True)
    
        # Crear y ejecutar worker de FreeFEM
        self.freefem_worker = FreeFEMWorker(edp_file_path)
        self.freefem_worker.message.connect(self.freefem_console.append)
        self.freefem_worker.finished.connect(self.on_freefem_finished)
        self.freefem_worker.start()

    def stop_freefem_simulation(self):
        if self.freefem_worker and self.freefem_worker.isRunning():
            self.freefem_worker.terminate()
            self.freefem_worker.wait()
            self.freefem_console.append("⏹️ Simulación FreeFEM detenida por el usuario")
        
        self.freefem_btn.setEnabled(True)
        self.freefem_run_btn.setEnabled(True)
        self.freefem_stop_btn.setEnabled(False)

    def on_freefem_finished(self, success):
        self.freefem_btn.setEnabled(True)
        self.freefem_run_btn.setEnabled(True)
        self.freefem_stop_btn.setEnabled(False)
        
        if success:
            self.freefem_console.append("✅ Simulación FreeFEM completada exitosamente")
            QMessageBox.information(self, "Éxito", "Simulación FreeFEM completada")
        else:
            self.freefem_console.append("❌ Simulación FreeFEM falló")
            QMessageBox.warning(self, "Error", "La simulación FreeFEM falló. Revisa la consola para más detalles.")

    def stop_mesh_generation(self):
        """Detiene la generación de mallas"""
        if self.gmsh_worker and self.gmsh_worker.isRunning():
            self.gmsh_worker.terminate()
            self.gmsh_worker.wait()
            self.mesh_console.append("⏹️ Generación de mallas detenida por el usuario")
        
        self.generate_btn.setEnabled(True)
        self.generate_btn_main.setEnabled(True)
        self.mesh_stop_btn.setEnabled(False)

    def generate_meshes(self):
        """Inicia proceso de generación de mallas"""
        if not hasattr(self.geometry_tab, 'geometries') or not self.geometry_tab.geometries:
            QMessageBox.warning(self, "Error", "No hay geometrías guardadas. Guarda primero las geometrías.")
            return

        self.generate_btn.setEnabled(False)
        self.generate_btn_main.setEnabled(False)
        self.mesh_stop_btn.setEnabled(True)
        self.mesh_console.clear()
        self.mesh_console.append("Iniciando generación de mallas...")

        from PyQt6.QtCore import QTimer
        QTimer.singleShot(100, self.execute_gmsh_main_thread)

    def execute_gmsh_main_thread(self):
        try:
            selected_geometry = self.geometry_combo.currentText()
            
            if selected_geometry in ["Geometry 0", "Both Geometries"]:
                geo_data = self.geometry_tab.geometries.get('geometry_0', {})
                if geo_data:
                    self.process_geometry_main_thread(geo_data, "Geometry_0", "Meshes/Th0/Th0")
                else:
                    self.mesh_console.append("No hay datos para Geometry 0")
            
            if selected_geometry in ["Geometry 1", "Both Geometries"]:
                geo_data = self.geometry_tab.geometries.get('geometry_1', {})
                if geo_data:
                    position = np.array(geo_data.get('position', [0., 0., 0.]))
                    coupling = geo_data.get('coupling_length', 0.0)
                    self.process_geometry_main_thread(geo_data, "Geometry_1", "Meshes/Th1/Th1", position, coupling)
                else:
                    self.mesh_console.append("No hay datos para Geometry 1")
        
            self.mesh_console.append("Generación de mallas completada exitosamente!")
            QMessageBox.information(self, "Éxito", "Generación de mallas completada")
        
        except Exception as e:
            error_msg = f"Error en generación de mallas: {str(e)}"
            self.mesh_console.append(f"ERROR: {error_msg}")
            QMessageBox.critical(self, "Error", error_msg)
    
        finally:
            self.generate_btn.setEnabled(True)
            self.generate_btn_main.setEnabled(True)
            self.mesh_stop_btn.setEnabled(False)

    def process_geometry_main_thread(self, geo_data, geo_name, base_name, position=None, coupling=0.0):
        self.mesh_console.append(f"Procesando {geo_name}...")
    
        initial = geo_data.get('initial_values', {})
        dimensions_list = geo_data.get('dimensions', [])
        h_values = geo_data.get('h_values', [2.0, 1.0, 0.5, 0.25])
    
        if not initial or not dimensions_list or not h_values:
            self.mesh_console.append(f"Sin datos completos para {geo_name}")
            return
    
        dim = dimensions_list[0]
        dimension = np.array([dim['length'], dim['width'], dim['height']])
        
        if position is None:
            position = np.array([0., 0., 0.])
    
        # Generar mallas con diferentes valores de h
        for i, h in enumerate(h_values):
            self.mesh_console.append(f"Generando malla {i+1}/{len(h_values)} con h={h}")
            mesh_name = base_name
            
            GenerateMesh(
                dimension=dimension,
                position=position,
                h=h,
                couplinglength=coupling,
                name=mesh_name
            )
            self.mesh_console.append(f"Malla {mesh_name}_{h}.mesh generada")
   
    def update_geometry_info(self):
        geometry_name = self.geometry_combo.currentText()
        if not geometry_name or not hasattr(self.geometry_tab, 'geometries'):
            self.geometry_info.clear()
            self.h_combo.clear()
            return

        if geometry_name == "Both Geometries":
            geo0 = self.geometry_tab.geometries.get('geometry_0', {})
            geo1 = self.geometry_tab.geometries.get('geometry_1', {})
            if geo0 and geo1:
                info_text = (
                    f"Geometry 0 (Length={geo0['initial_values']['length']}, "
                    f"Width={geo0['initial_values']['width']}, "
                    f"Height={geo0['initial_values']['height']}, "
                    f"h_values={geo0.get('h_values', [])})\n"
                    f"Geometry 1 (Length={geo1['initial_values']['length']}, "
                    f"Width={geo1['initial_values']['width']}, "
                    f"Height={geo1['initial_values']['height']}, "
                    f"h_values={geo1.get('h_values', [])})"
                )
                self.geometry_info.setText(info_text)

                # Poblar combo con los h_values de geo0 (suponemos iguales en geo1)
                self.h_combo.clear()
                h_values = geo0.get('h_values', [])
                self.h_combo.addItems([str(h) for h in h_values])
            else:
                self.geometry_info.setText("Faltan geometrías para mostrar información")
                self.h_combo.clear()
        else:
            geometry_key = geometry_name.lower().replace(' ', '_')
            geometry_data = self.geometry_tab.geometries.get(geometry_key)
            if geometry_data:
                info_text = (
                    f"Geometry (Length={geometry_data['initial_values']['length']}, "
                    f"Width={geometry_data['initial_values']['width']}, "
                    f"Height={geometry_data['initial_values']['height']}, "
                    f"h_values={geometry_data.get('h_values', [])})"
                )
                self.geometry_info.setText(info_text)

                # Poblar combo con los h_values de esta geometría
                self.h_combo.clear()
                h_values = geometry_data.get('h_values', [])
                self.h_combo.addItems([str(h) for h in h_values])
            else:
                self.geometry_info.setText("Geometría no encontrada")
                self.h_combo.clear()


                       
    def update_table(self, data=None):
        """Actualiza lista de materiales en la tabla izquierda"""
        self.materials_list.setRowCount(0)
        for material_data in self.data_list:
            row = self.materials_list.rowCount()
            self.materials_list.insertRow(row)
            self.materials_list.setItem(row, 0, QTableWidgetItem(material_data['material']))

    def show_details(self):
        """Muestra detalles del material seleccionado"""
        if not self.materials_list.selectedItems():
            return
        self.current_index = self.materials_list.currentRow()
        if 0 <= self.current_index < len(self.data_list):
            self.display_material_details(self.data_list[self.current_index])

    def display_material_details(self, material_data):
        self.details_table.setRowCount(0)
        row_count = 0
        
        # Parámetros obligatorios
        row_count = self.add_parameter_rows(material_data.get('thermal_conductivity', []), 
                                          "Thermal Conductivity", row_count)
        row_count = self.add_parameter_rows(material_data.get('thermal_diffusivity', []), 
                                          "Thermal Diffusivity", row_count)
        
        # Parámetros adicionales
        additional_params = material_data.get('additional_parameters', {})
        for param_name, points in additional_params.items():
            row_count = self.add_parameter_rows(points, param_name, row_count)

    def add_parameter_rows(self, points, param_name, start_row):
        """Añade filas para un parámetro específico"""
        if not points:
            # Si no hay puntos, mostrar al menos una fila vacía
            self.details_table.insertRow(start_row)
            self.details_table.setItem(start_row, 0, QTableWidgetItem(param_name))
            self.details_table.setItem(start_row, 1, QTableWidgetItem(""))
            self.details_table.setItem(start_row, 2, QTableWidgetItem(""))
            return start_row + 1
            
        for point in points:
            self.details_table.insertRow(start_row)
            self.details_table.setItem(start_row, 0, QTableWidgetItem(param_name))
            
            # Temperatura (puede estar presente o no)
            temp_text = ""
            if 'temperature' in point:
                temp_text = str(point['temperature'])
            self.details_table.setItem(start_row, 1, QTableWidgetItem(temp_text))
            
            # Valor (siempre presente)
            value_text = str(point.get('value', ''))
            self.details_table.setItem(start_row, 2, QTableWidgetItem(value_text))
            
            start_row += 1
        return start_row

    def generate_input_file(self):
        """Genera archivo de entrada para simulación con parámetros y geometría"""
        if not self.geometry_tab.geometries:
            QMessageBox.warning(self, "Error", "No hay geometrías guardadas. Guarda primero las geometrías.")
            return
        if not self.data_list:
            QMessageBox.warning(self, "Error", "No hay materiales guardados. Guarda primero los materiales.")
            return
        try:
            geo0 = self.geometry_tab.geometries.get('geometry_0', {})
            geo1 = self.geometry_tab.geometries.get('geometry_1', {})
            if not geo0 or not geo1:
                QMessageBox.warning(self, "Error", "Faltan geometrías para generar el archivo")
                return

            # Dimensiones
            LongTh0 = float(geo0['initial_values']['length'])
            WideTh0 = float(geo0['initial_values']['width'])
            ThickTh0 = float(geo0['initial_values']['height'])
            LongTh1 = float(geo1['initial_values']['length'])
            WideTh1 = float(geo1['initial_values']['width'])
            ThickTh1 = float(geo1['initial_values']['height'])
            CouplingThickness = float(geo1.get('coupling_length', 0.25))

            # Material
            material = self.data_list[0]
            additional_params = material.get('additional_parameters', {})

            def get_parameter_value(param_name, default=0.0):
                param_list = additional_params.get(param_name, [])
                if param_list and len(param_list) > 0:
                    return float(param_list[0].get('value', default))
                return default

            rho = get_parameter_value('rho', 0.0)
            h = get_parameter_value('h', 0.0)

            # Función para matrices
            def make_matrix_with_resize(param_list, matrix_name):
                if not param_list:
                    return f"""
        {matrix_name}.resize(1,2);
        {matrix_name} = [[0.0, 0.0]];"""
    
                n_points = len(param_list)
                matrix_str = "[" + ", ".join(f"[{p.get('temperature',0.0)}, {p.get('value',0.0)}]" for p in param_list) + "]"
                return f"""
        {matrix_name}.resize({n_points}, 2);
        {matrix_name} = {matrix_str};"""

            # Generar matrices dinámicas
            k_matrix_code = make_matrix_with_resize(material.get('thermal_conductivity', []), "k")
            Cp_matrix_code = make_matrix_with_resize(additional_params.get('Cp', []), "Cp")

            # speed y steps desde SourceTab
            speed, steps = self.source_tab.get_values()

            # ========================
            # Seleccionar malla por h
            # ========================
            try:
                selected_h = float(self.h_combo.currentText())
            except ValueError:
                QMessageBox.warning(self, "Error", "Selecciona un valor de h válido")
                return

            nameTh0 = f"Meshes/Th0/Th0_{selected_h}.mesh"
            nameTh1 = f"Meshes/Th1/Th1_{selected_h}.mesh"

            # ========================
            # Contenido del archivo IDP
            # ========================
            content = f"""macro InputData(LongTh0,LongTh1,WideTh0,WideTh1,ThickTh0,ThickTh1,CouplingThickness,rho,k,Cp,h,speed,steps,nameTh0,nameTh1)
{{
    LongTh0 = {LongTh0};
    LongTh1 = {LongTh1};
    WideTh0 = {WideTh0};
    WideTh1 = {WideTh1};
    ThickTh0 = {ThickTh0};
    ThickTh1 = {ThickTh1};
    CouplingThickness = {CouplingThickness};
    rho = {rho};
    {k_matrix_code}
    {Cp_matrix_code}
    h = {h};
    speed = {speed};
    steps = {steps};
    nameTh0 = "{nameTh0}";
    nameTh1 = "{nameTh1}";
}}
//
"""

            file_path, _ = QFileDialog.getSaveFileName(self, "Guardar Input File", "InputExample.idp", "IDP Files (*.idp)")
            if not file_path:
                return
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            QMessageBox.information(self, "Éxito", f"Archivo generado: {file_path}")

            print("=== CONTENIDO GENERADO ===")
            print(content)
            print("===========================")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo generar el archivo: {str(e)}")


    def save_file(self):
        if self.current_index < 0:
            QMessageBox.warning(self, "Error", "Select a material first")
            return
            
        material_data = self.data_list[self.current_index]
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Material", material_data['material'], 
            "JSON Files (*.json);;CSV Files (*.csv)")
        
        if not file_path:
            return
            
        try:
            if file_path.endswith('.csv'):
                self.save_csv(file_path, material_data)
            else:
                self.save_json(file_path, material_data)
            QMessageBox.information(self, "Success", f"Saved: {file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Save failed: {str(e)}")

    def save_json(self, file_path, material_data):
        file_path = file_path if file_path.endswith('.json') else file_path + '.json'
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(material_data, f, indent=4)

    def save_csv(self, file_path, material_data):
        file_path = file_path if file_path.endswith('.csv') else file_path + '.csv'
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["Material", "Parameter", "Temperature", "Value"])
            material = material_data['material']
            for param_name in ['thermal_conductivity', 'thermal_diffusivity']:
                for point in material_data[param_name]:
                    writer.writerow([material, param_name.replace('_', ' ').title(), 
                                   point['temperature'], point['value']])
            for param_name, points in material_data.get('additional_parameters', {}).items():
                for point in points:
                    writer.writerow([material, param_name, point['temperature'], point['value']])

    def load_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Load Data", "", "JSON Files (*.json);;CSV Files (*.csv)")
        if not file_path:
            return
            
        try:
            if file_path.endswith('.json'):
                with open(file_path, 'r', encoding='utf-8') as f:
                    loaded_data = json.load(f)
            else:
                loaded_data = self.load_csv(file_path)
            self.process_loaded_data(loaded_data)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Load failed: {str(e)}")

    def load_csv(self, file_path):
        materials_dict = {}
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                material_name = row['Material']
                if material_name not in materials_dict:
                    materials_dict[material_name] = {
                        'material': material_name,
                        'thermal_conductivity': [],
                        'thermal_diffusivity': [],
                        'additional_parameters': {}
                    }
                param_name = row['Parameter']
                if param_name.lower() == 'thermal conductivity':
                    materials_dict[material_name]['thermal_conductivity'].append({
                        'temperature': float(row['Temperature']),
                        'value': float(row['Value'])
                    })
                elif param_name.lower() == 'thermal diffusivity':
                    materials_dict[material_name]['thermal_diffusivity'].append({
                        'temperature': float(row['Temperature']),
                        'value': float(row['Value'])
                    })
                else:
                    if param_name not in materials_dict[material_name]['additional_parameters']:
                        materials_dict[material_name]['additional_parameters'][param_name] = []
                    materials_dict[material_name]['additional_parameters'][param_name].append({
                        'temperature': float(row['Temperature']),
                        'value': float(row['Value'])
                    })
        return list(materials_dict.values())

    def process_loaded_data(self, loaded_data):
        if isinstance(loaded_data, list):
            self.handle_multiple_materials(loaded_data)
        elif isinstance(loaded_data, dict):
            self.handle_single_material(loaded_data)

    def handle_single_material(self, material_data):
        existing_index = next((i for i, m in enumerate(self.data_list) 
                             if m['material'] == material_data['material']), -1)
        if existing_index >= 0:
            if QMessageBox.question(self, "Confirm", 
                                  f"Replace '{material_data['material']}'?") == QMessageBox.StandardButton.Yes:
                self.data_list[existing_index] = material_data
                self.update_table()
                self.materials_list.selectRow(existing_index)
        else:
            self.data_list.append(material_data)
            self.update_table()
            self.materials_list.selectRow(len(self.data_list) - 1)

    def handle_multiple_materials(self, materials_list):
        dialog = MaterialSelectionDialog(materials_list, self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.selected_material:
            self.handle_single_material(dialog.selected_material)

    def delete_material(self):
        if self.current_index >= 0:
            self.data_list.pop(self.current_index)
            self.materials_list.removeRow(self.current_index)
            self.details_table.setRowCount(0)
            self.current_index = -1

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GUI")   # Título de la ventana principal
        self.resize(1200, 800)       # Tamaño inicial
        self.data_list = []          # Lista global de materiales

        # Crear tabs/pestañas
        self.geometry_tab = GeometryTab()                    # Pestaña de geometrías
        self.materials_tab = MaterialsTab(self.add_material) # Pestaña de materiales con callback
        self.source_tab = SourceTab()                        # Pestaña de parámetros (speed, steps)
        self.main_tab = MainTab(self.data_list, self.geometry_tab, self.source_tab)  # Pestaña principal

        # Widget contenedor de pestañas
        self.tab_widget = QTabWidget()
        self.tab_widget.addTab(self.main_tab, "Main")
        self.tab_widget.addTab(self.materials_tab, "Materials")
        self.tab_widget.addTab(self.geometry_tab, "Geometry")
        self.tab_widget.addTab(self.source_tab, "Heat Source")

        self.setCentralWidget(self.tab_widget)  # Colocar tabs como central

    def add_material(self, data):
        """Añade material a la lista global y actualiza la tabla en MainTab"""
        self.data_list.append(data)
        self.main_tab.update_table()


# Bloque principal
if __name__ == "__main__":
    app = QApplication(sys.argv)  # Crear aplicación Qt
    window = MainWindow()         # Instanciar ventana principal
    window.show()                 # Mostrar ventana
    sys.exit(app.exec())          # Ejecutar bucle de eventos
