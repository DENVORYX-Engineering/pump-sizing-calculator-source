import json
from datetime import date
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QTabWidget,
    QLineEdit, QComboBox, QDoubleSpinBox, QPushButton, QLabel, QFileDialog,
    QMessageBox, QGroupBox, QScrollArea
)
from pump_sizing.models import Fluid, PipeSegment, Boundary, FlowCase, Efficiencies
from pump_sizing.engine import calculate_case
from pump_sizing.water_properties import water_from_temperature


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.language = "en"
        self.fields = {}
        self.field_labels = {}
        self.setMinimumSize(1050, 720)
        self.setWindowTitle("DENVORYX Engineering | Pump Sizing Calculator")
        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        header = QHBoxLayout()
        self.brand = QLabel("DENVORYX ENGINEERING  |  PUMP SIZING CALCULATOR")
        self.brand.setStyleSheet("font-size:18px;font-weight:700;padding:8px;color:#16345c")
        header.addWidget(self.brand)
        header.addStretch(1)
        self.lang_button = QPushButton("فارسی")
        self.lang_button.clicked.connect(self.toggle_language)
        header.addWidget(self.lang_button)
        outer.addLayout(header)
        self.tabs = QTabWidget()
        outer.addWidget(self.tabs, 1)
        self._build_tabs()
        actions = QHBoxLayout()
        self.status = QLabel("Prototype UI — calculation integration is the next development step.")
        actions.addWidget(self.status, 1)
        self.save_button = QPushButton("Save Project")
        self.save_button.clicked.connect(self.save_project)
        self.open_button = QPushButton("Open Project")
        self.open_button.clicked.connect(self.open_project)
        self.calculate_button = QPushButton("Calculate")
        self.calculate_button.clicked.connect(self.calculate)
        actions.addWidget(self.open_button)
        actions.addWidget(self.save_button)
        actions.addWidget(self.calculate_button)
        outer.addLayout(actions)
        self._apply_language()

    def _add_form_tab(self, key, title_en, title_fa, fields):
        page = QWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        form = QFormLayout(content)
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        for name, label_en, label_fa, kind, default, choices in fields:
            if kind == "combo":
                widget = QComboBox()
                widget.addItems(choices)
                if default in choices:
                    widget.setCurrentText(default)
            elif kind == "number":
                widget = QDoubleSpinBox()
                widget.setRange(-1e9, 1e9)
                widget.setDecimals(10)
                widget.setValue(float(default))
                widget.setSingleStep(1.0)
            else:
                widget = QLineEdit(str(default))
            widget.setObjectName(name)
            self.fields[name] = widget
            label_widget = QLabel(label_en)
            self.field_labels[name] = (label_widget, label_en, label_fa)
            if isinstance(widget, QComboBox):
                for index, choice in enumerate(choices):
                    widget.setItemData(index, choice, Qt.UserRole)
            form.addRow(label_widget, widget)
        scroll.setWidget(content)
        layout = QVBoxLayout(page)
        layout.addWidget(scroll)
        self.tabs.addTab(page, title_en)
        self.tab_titles.append((title_en, title_fa))

    def _build_tabs(self):
        self.tab_titles = []
        self._add_form_tab("project", "Project & Fluid", "پروژه و سیال", [
            ("project_name", "Project Name", "نام پروژه", "text", "New Pump Project", None),
            ("project_number", "Project Number", "شماره پروژه", "text", "", None),
            ("client", "Client / Company", "کارفرما / شرکت", "text", "", None),
            ("engineer", "Engineer", "مهندس محاسب", "text", "", None),
            ("calculation_date", "Calculation Date", "تاریخ محاسبه", "text", date.today().isoformat(), None),
            ("unit_system", "Unit System", "سیستم واحدها", "combo", "SI", ["SI", "English"]),
            ("fluid_type", "Fluid Type", "نوع سیال", "combo", "Water", ["Water", "Custom Fluid"]),
            ("temperature_c", "Water Temperature (°C)", "دمای آب (°C)", "number", 20, None),
            ("density", "Density (kg/m³)", "چگالی (kg/m³)", "number", 998.2, None),
            ("kinematic_viscosity", "Kinematic Viscosity (m²/s)", "ویسکوزیته سینماتیکی (m²/s)", "number", 1.004e-6, None),
            ("vapor_pressure", "Vapor Pressure (Pa abs)", "فشار بخار (Pa abs)", "number", 2339, None),
        ])
        self._add_form_tab("source", "Suction Source", "منبع مکش", [
            ("source_type", "Source Type", "نوع منبع", "combo", "Open Tank", ["Open Tank", "Pressurized Line"]),
            ("source_pressure", "Source Pressure (Pa)", "فشار منبع (Pa)", "number", 0, None),
            ("source_pressure_type", "Pressure Type", "نوع فشار", "combo", "Gauge", ["Gauge", "Absolute"]),
            ("source_elevation", "Source Elevation (m)", "تراز منبع (m)", "number", 0, None),
            ("source_velocity", "Boundary Velocity (m/s)", "سرعت در مرز (m/s)", "number", 0, None),
            ("atmospheric_pressure", "Local Atmospheric Pressure (Pa)", "فشار جو محلی (Pa)", "number", 101325, None),
        ])
        self._add_form_tab("suction", "Suction Line", "خط مکش", [
            ("suction_segment_name", "Segment Name", "نام قطعه", "text", "Suction-01", None),
            ("suction_length", "Length (m)", "طول (m)", "number", 10, None),
            ("suction_diameter", "Internal Diameter (m)", "قطر داخلی (m)", "number", 0.1, None),
            ("suction_roughness", "Absolute Roughness (m)", "زبری مطلق (m)", "number", 0.000045, None),
            ("suction_hw_c", "Hazen-Williams C", "ضریب C هیزن-ویلیامز", "number", 130, None),
            ("suction_fittings_note", "Fittings", "اتصالات و شیرآلات", "text", "Add detailed fitting catalog in next UI iteration", None),
        ])
        self._add_form_tab("destination", "Discharge Destination", "مقصد دهش", [
            ("destination_type", "Destination Type", "نوع مقصد", "combo", "Open Tank", ["Open Tank", "Pressurized Line"]),
            ("destination_pressure", "Destination Pressure (Pa)", "فشار مقصد (Pa)", "number", 0, None),
            ("destination_pressure_type", "Pressure Type", "نوع فشار", "combo", "Gauge", ["Gauge", "Absolute"]),
            ("destination_elevation", "Destination Elevation (m)", "تراز مقصد (m)", "number", 12, None),
            ("destination_velocity", "Boundary Velocity (m/s)", "سرعت در مرز (m/s)", "number", 0, None),
        ])
        self._add_form_tab("discharge", "Discharge Line", "خط دهش", [
            ("discharge_segment_name", "Segment Name", "نام قطعه", "text", "Discharge-01", None),
            ("discharge_length", "Length (m)", "طول (m)", "number", 50, None),
            ("discharge_diameter", "Internal Diameter (m)", "قطر داخلی (m)", "number", 0.08, None),
            ("discharge_roughness", "Absolute Roughness (m)", "زبری مطلق (m)", "number", 0.000045, None),
            ("discharge_hw_c", "Hazen-Williams C", "ضریب C هیزن-ویلیامز", "number", 130, None),
            ("discharge_fittings_note", "Fittings", "اتصالات و شیرآلات", "text", "Add detailed fitting catalog in next UI iteration", None),
        ])
        self._add_form_tab("flow", "Flow & Efficiency", "دبی و راندمان", [
            ("flow_mode", "Flow Input Mode", "روش ورود دبی", "combo", "Direct Flow Rate", ["Direct Flow Rate", "Volume / Transfer Time", "Multiple Flow Points"]),
            ("flow_rate", "Flow Rate (m³/h)", "دبی (m³/h)", "number", 25, None),
            ("volume", "Transfer Volume (m³)", "حجم انتقال (m³)", "number", 0, None),
            ("transfer_time", "Transfer Time (h)", "زمان انتقال (h)", "number", 0, None),
            ("pump_efficiency", "Pump Efficiency", "راندمان پمپ", "number", 0.7, None),
            ("motor_efficiency", "Motor Efficiency", "راندمان موتور", "number", 0.9, None),
            ("transmission_efficiency", "Transmission Efficiency", "راندمان انتقال قدرت", "number", 1.0, None),
            ("service_margin", "Motor Sizing Margin (%)", "حاشیه انتخاب موتور (%)", "number", 10, None),
            ("npshr", "NPSHr from Manufacturer (m)", "NPSHr طبق کاتالوگ سازنده (m)", "number", 0, None),
            ("pump_shaft_elevation", "Pump Shaft Elevation (m)", "تراز محور پمپ (m)", "number", 0, None),
        ])
        self._add_form_tab("settings", "Calculation Settings", "تنظیمات محاسبات", [
            ("friction_method", "Friction Method", "روش افت اصطکاکی", "combo", "Darcy-Weisbach", ["Darcy-Weisbach", "Hazen-Williams"]),
            ("friction_factor_method", "Darcy Friction Factor", "روش ضریب اصطکاک دارسی", "combo", "Swamee-Jain", ["Swamee-Jain", "Colebrook-White"]),
            ("precision", "Display Decimal Places", "تعداد ارقام اعشار", "number", 3, None),
            ("report_language", "Report Language", "زبان گزارش", "combo", "English", ["English", "Persian"]),
        ])
        self._add_form_tab("results", "Results & Reports", "نتایج و گزارش‌ها", [
            ("results_status", "Calculation Status", "وضعیت محاسبه", "text", "Not calculated", None),
            ("results_note", "Results", "نتایج", "text", "Calculation and report generation will be connected after the input forms are completed.", None),
        ])

    def toggle_language(self):
        self.language = "fa" if self.language == "en" else "en"
        self._apply_language()

    def _apply_language(self):
        fa = self.language == "fa"
        for i, (en, fa_title) in enumerate(self.tab_titles):
            self.tabs.setTabText(i, fa_title if fa else en)
        self.lang_button.setText("English" if fa else "فارسی")
        self.setLayoutDirection(Qt.RightToLeft if fa else Qt.LeftToRight)
        for name, (label, en, fa_label) in self.field_labels.items():
            label.setText(fa_label if fa else en)
        choice_translations = {
            "SI": "SI", "English": "انگلیسی", "Water": "آب", "Custom Fluid": "سیال سفارشی",
            "Open Tank": "مخزن باز", "Pressurized Line": "خط تحت فشار",
            "Gauge": "گیج", "Absolute": "مطلق",
            "Direct Flow Rate": "ورود مستقیم دبی", "Volume / Transfer Time": "حجم / زمان انتقال",
            "Multiple Flow Points": "چند نقطه دبی", "Darcy-Weisbach": "دارسی–ویسباخ",
            "Hazen-Williams": "هیزن–ویلیامز", "Swamee-Jain": "سوآمی–جین",
            "Colebrook-White": "کولبروک–وایت", "English": "انگلیسی", "Persian": "فارسی"
        }
        for widget in self.fields.values():
            if isinstance(widget, QComboBox):
                current = widget.currentData(Qt.UserRole)
                for index in range(widget.count()):
                    canonical = widget.itemData(index, Qt.UserRole)
                    widget.setItemText(index, choice_translations.get(canonical, canonical) if fa else canonical)
                if current is not None:
                    widget.setCurrentIndex(max(0, widget.findData(current, Qt.UserRole)))
        self.brand.setText("DENVORYX ENGINEERING  |  محاسبه‌گر انتخاب پمپ" if fa else "DENVORYX ENGINEERING  |  PUMP SIZING CALCULATOR")
        self.status.setText("آماده محاسبه" if fa else "Ready to calculate")
        self.save_button.setText("ذخیره پروژه" if fa else "Save Project")
        self.open_button.setText("بازکردن پروژه" if fa else "Open Project")
        self.calculate_button.setText("محاسبه" if fa else "Calculate")

    def _collect(self):
        data = {"schema_version": 1, "application": "DENVORYX Pump Sizing Calculator", "inputs": {}}
        for name, widget in self.fields.items():
            if isinstance(widget, QComboBox):
                value = widget.currentData(Qt.UserRole) or widget.currentText()
            elif isinstance(widget, QDoubleSpinBox):
                value = widget.value()
            else:
                value = widget.text()
            data["inputs"][name] = value
        return data

    def save_project(self):
        path, _ = QFileDialog.getSaveFileName(self, "ذخیره پروژه پمپ" if self.language == "fa" else "Save Pump Project", "PumpProject.json", "پروژه پمپ (*.json)" if self.language == "fa" else "Pump Project (*.json)")
        if not path:
            return
        try:
            Path(path).write_text(json.dumps(self._collect(), ensure_ascii=False, indent=2), encoding="utf-8")
            QMessageBox.information(self, "ذخیره شد" if self.language == "fa" else "Saved", "اطلاعات پروژه با موفقیت ذخیره شد." if self.language == "fa" else "Project data saved successfully.")
        except OSError as exc:
            QMessageBox.critical(self, "خطای ذخیره" if self.language == "fa" else "Save Error", str(exc))

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(self, "بازکردن پروژه پمپ" if self.language == "fa" else "Open Pump Project", "", "پروژه پمپ (*.json)" if self.language == "fa" else "Pump Project (*.json)")
        if not path:
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            values = data.get("inputs", {})
            for name, value in values.items():
                widget = self.fields.get(name)
                if widget is None:
                    continue
                if isinstance(widget, QComboBox):
                    widget.setCurrentText(str(value))
                elif isinstance(widget, QDoubleSpinBox):
                    widget.setValue(float(value))
                else:
                    widget.setText(str(value))
            QMessageBox.information(self, "باز شد" if self.language == "fa" else "Opened", "اطلاعات پروژه با موفقیت بارگذاری شد." if self.language == "fa" else "Project data loaded successfully.")
        except (OSError, ValueError, TypeError) as exc:
            QMessageBox.critical(self, "خطای بازکردن" if self.language == "fa" else "Open Error", f"بازکردن فایل پروژه ممکن نبود:\n{exc}" if self.language == "fa" else f"Could not open project file:\n{exc}")

    def _value(self, key):
        widget = self.fields[key]
        if isinstance(widget, QComboBox):
            return widget.currentData(Qt.UserRole) or widget.currentText()
        if isinstance(widget, QDoubleSpinBox):
            return widget.value()
        return widget.text()

    def _set_result(self, key, value):
        widget = self.fields[key]
        if isinstance(widget, QLineEdit):
            widget.setText(str(value))

    def calculate(self):
        try:
            # Version 0.4 integrates the current single-segment-per-path UI
            # with the tested calculation engine. All engine values are SI.
            if self._value("fluid_type") == "Water":
                fluid = water_from_temperature(self._value("temperature_c"))
                # Keep the visible property fields synchronized with IAPWS.
                self.fields["density"].setValue(fluid.density_kg_m3)
                self.fields["kinematic_viscosity"].setValue(fluid.nu_m2_s)
                self.fields["vapor_pressure"].setValue(fluid.vapor_pressure_pa_abs)
            else:
                fluid = Fluid(
                    density_kg_m3=self._value("density"),
                    nu_m2_s=self._value("kinematic_viscosity"),
                    vapor_pressure_pa_abs=self._value("vapor_pressure"),
                    name="Custom Fluid",
                )

            atm = self._value("atmospheric_pressure")
            source_kind = "open" if self._value("source_type") == "Open Tank" else "pressurized"
            dest_kind = "open" if self._value("destination_type") == "Open Tank" else "pressurized"
            source = Boundary(
                kind=source_kind,
                elevation_m=self._value("source_elevation"),
                pressure_pa=self._value("source_pressure"),
                pressure_type=self._value("source_pressure_type").lower(),
                velocity_m_s=self._value("source_velocity"),
                atmospheric_pressure_pa=atm,
            )
            destination = Boundary(
                kind=dest_kind,
                elevation_m=self._value("destination_elevation"),
                pressure_pa=self._value("destination_pressure"),
                pressure_type=self._value("destination_pressure_type").lower(),
                velocity_m_s=self._value("destination_velocity"),
                atmospheric_pressure_pa=atm,
            )
            suction = (PipeSegment(
                name=self._value("suction_segment_name"),
                length_m=self._value("suction_length"),
                diameter_m=self._value("suction_diameter"),
                roughness_m=self._value("suction_roughness"),
                hazen_williams_c=self._value("suction_hw_c"),
            ),)
            discharge = (PipeSegment(
                name=self._value("discharge_segment_name"),
                length_m=self._value("discharge_length"),
                diameter_m=self._value("discharge_diameter"),
                roughness_m=self._value("discharge_roughness"),
                hazen_williams_c=self._value("discharge_hw_c"),
            ),)
            mode = self._value("flow_mode")
            if mode == "Volume / Transfer Time":
                volume, hours = self._value("volume"), self._value("transfer_time")
                if volume <= 0 or hours <= 0:
                    raise ValueError("Transfer volume and transfer time must both be greater than zero.")
                q_m3_s = (volume / hours) / 3600.0
            elif mode == "Multiple Flow Points":
                raise ValueError("Multiple Flow Points will be enabled in the next calculation update. Use Direct Flow Rate for this version.")
            else:
                q_m3_s = self._value("flow_rate") / 3600.0
            if self._value("unit_system") == "English":
                raise ValueError("English-unit input conversion is not yet connected. Please select SI for this version.")

            method = "darcy" if self._value("friction_method") == "Darcy-Weisbach" else "hazen_williams"
            ff_method = "swamee_jain" if self._value("friction_factor_method") == "Swamee-Jain" else "colebrook_white"
            result = calculate_case(
                fluid=fluid,
                suction_boundary=source,
                discharge_boundary=destination,
                suction_segments=suction,
                discharge_segments=discharge,
                flow=FlowCase(q_m3_s, method, ff_method),
                efficiencies=Efficiencies(
                    pump=self._value("pump_efficiency"),
                    motor=self._value("motor_efficiency"),
                    transmission=self._value("transmission_efficiency"),
                ),
                pump_shaft_elevation_m=self._value("pump_shaft_elevation"),
                npshr_m=self._value("npshr") if self._value("npshr") > 0 else None,
            )
            precision = max(0, min(6, int(self._value("precision"))))
            fmt = lambda x: "—" if x is None else f"{x:.{precision}f}"
            rows = [
                f"Flow rate: {result['flow_m3_s']*3600:.{precision}f} m³/h",
                f"Suction loss: {fmt(result['suction_total_loss_m'])} m",
                f"Discharge loss: {fmt(result['discharge_total_loss_m'])} m",
                f"Total Dynamic Head (TDH): {fmt(result['tdh_m'])} m",
                f"Hydraulic power: {fmt(result['hydraulic_power_w']/1000)} kW",
                f"Pump shaft power: {fmt(None if result['pump_shaft_power_w'] is None else result['pump_shaft_power_w']/1000)} kW",
                f"Motor mechanical output required: {fmt(None if result['motor_mechanical_output_required_w'] is None else result['motor_mechanical_output_required_w']/1000)} kW",
                f"Electrical input power: {fmt(None if result['electrical_input_power_w'] is None else result['electrical_input_power_w']/1000)} kW",
                f"NPSHa: {fmt(result['npsha_m'])} m",
                f"NPSHr: {fmt(result['npshr_m'])} m",
                f"NPSH margin: {fmt(result['npsh_margin_m'])} m",
            ]
            if self.language == "fa":
                translations = {
                    "Flow rate": "دبی", "Suction loss": "افت خط مکش", "Discharge loss": "افت خط دهش",
                    "Total Dynamic Head (TDH)": "هد دینامیکی کل (TDH)", "Hydraulic power": "توان هیدرولیکی",
                    "Pump shaft power": "توان محور پمپ", "Motor mechanical output required": "توان مکانیکی خروجی موردنیاز موتور",
                    "Electrical input power": "توان ورودی الکتریکی", "NPSHa": "NPSHa", "NPSHr": "NPSHr",
                    "NPSH margin": "حاشیه NPSH"
                }
                rows = [next((f"{fa_label}:" + row.split(":", 1)[1] for en_label, fa_label in translations.items() if row.startswith(en_label + ":")), row) for row in rows]
                if result["warnings"]:
                    rows.append("هشدارها:")
            elif result["warnings"]:
                rows.append("WARNINGS:")
            if result["warnings"]:
                rows.extend(f"- {w}" for w in result["warnings"])
            self._set_result("results_status", "Calculated successfully")
            self._set_result("results_note", " | ".join(rows))
            self.tabs.setCurrentIndex(7)
            self.status.setText("Calculation completed" if self.language == "en" else "محاسبه با موفقیت انجام شد")
            QMessageBox.information(self, "محاسبه" if self.language == "fa" else "Calculation", "محاسبه انجام شد. زبانه نتایج را ببینید." if self.language == "fa" else "Calculation completed. See Results & Reports tab.")
        except Exception as exc:
            self.status.setText("Calculation failed" if self.language == "en" else "خطا در محاسبه")
            QMessageBox.critical(self, "خطای محاسبه" if self.language == "fa" else "Calculation Error", str(exc))
