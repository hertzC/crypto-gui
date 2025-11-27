from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox

class RiskWindow(QWidget):
    total_risk_fields = [
            ("Delta", "mDelta"),
            ("Cash Delta", "mCashDelta"),
            ("Gamma", "mGamma"),
            ("Theta", "mTheta"),
            ("Vega", "mVega"),
            ("IV Risk", "mIVRisk"),
            ("Slope Risk", "mSlopeRisk"),
            ("Call Curvature Risk", "mCallCurvatureRisk"),
            ("Put Curvature Risk", "mPutCurvatureRisk"),
        ]
    expiry_labels = {}

    expiries_added = []
    def __init__(self, geometry):
        super().__init__()
        self.setWindowTitle("Risk")
        self.setGeometry(geometry)

        self.risk_layout = QVBoxLayout(self)

        # Labels for "Total Risk" and per-expiry risk
        self.total_risk_group = QGroupBox("Total Risk")
        self.total_risk_layout = QHBoxLayout()
        self.total_risk_labels = {}
        for label, field in self.total_risk_fields:
            name_label = QLabel(f"{label}:")
            value_label = QLabel("-")
            self.total_risk_layout.addWidget(name_label)
            self.total_risk_layout.addWidget(value_label)
            self.total_risk_labels[field] = value_label

        # self.total_risk_layout.addStretch()
        self.total_risk_group.setLayout(self.total_risk_layout)
        self.risk_layout.addWidget(self.total_risk_group)
            

    def add_expiry(self, expiry):
        print(f"Adding expiry: {expiry}")
        if expiry not in self.expiries_added:
            self.expiries_added.append(expiry)
            expiry_group = QGroupBox(f"Expiry: {expiry}")
            expiry_layout = QHBoxLayout()
            self.expiry_labels[int(expiry)] = {}
            for label, field in self.total_risk_fields:
                name_label = QLabel(f"{label}:")
                value_label = QLabel("-")
                expiry_layout.addWidget(name_label)
                expiry_layout.addWidget(value_label)
                self.expiry_labels[int(expiry)][field] = value_label
            expiry_group.setLayout(expiry_layout)
            self.risk_layout.addWidget(expiry_group)

    def update_risk(self, risk_update):
        total = risk_update.mTotalRiskInfo
        for label, field in self.total_risk_fields:
            value = getattr(total, field)
            self.total_risk_labels[field].setText(f"{value:0.5f}")


        for iterExp in range(risk_update.mCount):
            expiry_risk = risk_update.mRiskInfo[iterExp]
            for field, label_widget in self.expiry_labels[int(expiry_risk.mExpiryDate)].items():
                value = getattr(expiry_risk, field)
                label_widget.setText(f"{value:0.5f}")