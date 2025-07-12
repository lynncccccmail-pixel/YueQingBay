from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QLabel, QComboBox, QGroupBox, QFileDialog, QSpinBox,
                             QProgressBar, QMessageBox, QScrollArea, QTableWidget,
                             QTableWidgetItem)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class AnalysisWorker(QThread):
    """时空分析工作线程"""
    progress = pyqtSignal(int)
    finished = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, data, params):
        super().__init__()
        self.data = data
        self.params = params

    def run(self):
        try:
            # 模拟分析过程
            for i in range(101):
                self.progress.emit(i)
                self.msleep(50)

            # 模拟分析结果
            results = {
                'trend': np.random.rand(100),
                'spatial_pattern': np.random.rand(10, 10),
                'statistics': {
                    'mean': np.random.rand(),
                    'std': np.random.rand(),
                    'max': np.random.rand(),
                    'min': np.random.rand()
                }
            }
            self.finished.emit(results)
        except Exception as e:
            logger.error(f"Analysis error: {str(e)}")
            self.error.emit(str(e))


class SpatiotemporalAnalysisTab(QWidget):
    def __init__(self):
        super().__init__()
        self.data = None
        self.results = None
        self.initUI()

    def initUI(self):
        # 创建主滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        main_widget = QWidget()
        layout = QVBoxLayout(main_widget)

        # 数据加载部分
        data_group = self.createDataLoadGroup()
        layout.addWidget(data_group)

        # 分析参数部分
        param_group = self.createParamGroup()
        layout.addWidget(param_group)

        # 分析控制部分
        control_group = self.createControlGroup()
        layout.addWidget(control_group)

        # 结果显示部分
        results_group = self.createResultsGroup()
        layout.addWidget(results_group)

        scroll.setWidget(main_widget)
        main_layout = QVBoxLayout()
        main_layout.addWidget(scroll)
        self.setLayout(main_layout)

    def createDataLoadGroup(self):
        group = QGroupBox("数据加载")
        layout = QVBoxLayout()

        # 数据加载控件
        data_layout = QHBoxLayout()
        load_btn = QPushButton("加载数据")
        load_btn.clicked.connect(self.loadData)
        self.data_label = QLabel("未加载数据")
        data_layout.addWidget(load_btn)
        data_layout.addWidget(self.data_label)
        layout.addLayout(data_layout)

        # 数据预览表格
        self.preview_table = QTableWidget()
        layout.addWidget(self.preview_table)

        group.setLayout(layout)
        return group

    def createParamGroup(self):
        group = QGroupBox("分析参数")
        layout = QVBoxLayout()

        # 水质参数选择
        param_layout = QHBoxLayout()
        param_layout.addWidget(QLabel("水质参数:"))
        self.water_param = QComboBox()
        self.water_param.addItems(["总氮", "总磷", "叶绿素", "浊度"])
        param_layout.addWidget(self.water_param)
        layout.addLayout(param_layout)

        # 时间范围设置
        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("时间范围(月):"))
        self.time_range = QSpinBox()
        self.time_range.setRange(1, 120)
        self.time_range.setValue(12)
        time_layout.addWidget(self.time_range)
        layout.addLayout(time_layout)

        # 分析方法选择
        method_layout = QHBoxLayout()
        method_layout.addWidget(QLabel("分析方法:"))
        self.analysis_method = QComboBox()
        self.analysis_method.addItems(["趋势分析", "空间分布", "相关性分析"])
        method_layout.addWidget(self.analysis_method)
        layout.addLayout(method_layout)

        group.setLayout(layout)
        return group

    def createControlGroup(self):
        group = QGroupBox("分析控制")
        layout = QVBoxLayout()

        # 进度条
        self.progress_bar = QProgressBar()
        layout.addWidget(self.progress_bar)

        # 控制按钮
        btn_layout = QHBoxLayout()
        self.start_btn = QPushButton("开始分析")
        self.start_btn.clicked.connect(self.startAnalysis)
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.cancelAnalysis)
        self.cancel_btn.setEnabled(False)
        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)

        group.setLayout(layout)
        return group

    def createResultsGroup(self):
        group = QGroupBox("分析结果")
        layout = QVBoxLayout()

        # 结果图表
        self.figure = Figure(figsize=(8, 6))
        self.canvas = FigureCanvasQTAgg(self.figure)
        layout.addWidget(self.canvas)

        # 统计结果
        self.results_table = QTableWidget()
        self.results_table.setMaximumHeight(150)
        layout.addWidget(self.results_table)

        # 导出按钮
        export_btn = QPushButton("导出结果")
        export_btn.clicked.connect(self.exportResults)
        layout.addWidget(export_btn)

        group.setLayout(layout)
        return group

    def loadData(self):
        """加载数据"""
        try:
            file_name, _ = QFileDialog.getOpenFileName(
                self,
                "选择数据文件",
                "",
                "CSV files (*.csv);;Excel files (*.xlsx)"
            )

            if file_name:
                if file_name.endswith('.csv'):
                    self.data = pd.read_csv(file_name)
                else:
                    self.data = pd.read_excel(file_name)

                self.data_label.setText(f"已加载: {file_name}")
                self.updatePreview()
                self.start_btn.setEnabled(True)

        except Exception as e:
            logger.error(f"Error loading data: {str(e)}")
            QMessageBox.warning(self, "错误", f"加载数据失败: {str(e)}")

    def updatePreview(self):
        """更新数据预览"""
        if self.data is not None:
            n_rows = min(10, len(self.data))
            self.preview_table.setRowCount(n_rows)
            self.preview_table.setColumnCount(len(self.data.columns))
            self.preview_table.setHorizontalHeaderLabels(self.data.columns)

            for i in range(n_rows):
                for j, col in enumerate(self.data.columns):
                    item = QTableWidgetItem(str(self.data.iloc[i, j]))
                    self.preview_table.setItem(i, j, item)

            self.preview_table.resizeColumnsToContents()

    def startAnalysis(self):
        """开始分析"""
        if self.data is None:
            QMessageBox.warning(self, "警告", "请先加载数据")
            return

        try:
            # 获取分析参数
            params = {
                'parameter': self.water_param.currentText(),
                'time_range': self.time_range.value(),
                'method': self.analysis_method.currentText()
            }

            # 创建并启动工作线程
            self.worker = AnalysisWorker(self.data, params)
            self.worker.progress.connect(self.updateProgress)
            self.worker.finished.connect(self.showResults)
            self.worker.error.connect(self.handleError)
            self.worker.start()

            # 更新界面状态
            self.start_btn.setEnabled(False)
            self.cancel_btn.setEnabled(True)
            self.progress_bar.setValue(0)

        except Exception as e:
            logger.error(f"Error starting analysis: {str(e)}")
            QMessageBox.warning(self, "错误", f"启动分析失败: {str(e)}")

    def cancelAnalysis(self):
        """取消分析"""
        if hasattr(self, 'worker') and self.worker.isRunning():
            self.worker.terminate()
            self.worker.wait()
            self.progress_bar.setValue(0)
            self.start_btn.setEnabled(True)
            self.cancel_btn.setEnabled(False)
            QMessageBox.information(self, "提示", "分析已取消")

    def updateProgress(self, value):
        """更新进度条"""
        self.progress_bar.setValue(value)

    def showResults(self, results):
        """显示分析结果"""
        try:
            self.results = results

            # 更新可视化
            self.updateVisualization()

            # 更新统计结果表格
            self.updateResultsTable()

            # 恢复界面状态
            self.start_btn.setEnabled(True)
            self.cancel_btn.setEnabled(False)

        except Exception as e:
            logger.error(f"Error showing results: {str(e)}")
            self.handleError(str(e))

    def updateVisualization(self):
        """更新结果可视化"""
        try:
            self.figure.clear()

            method = self.analysis_method.currentText()
            if method == "趋势分析":
                ax = self.figure.add_subplot(111)
                ax.plot(self.results['trend'])
                ax.set_title("趋势分析结果")
                ax.set_xlabel("时间")
                ax.set_ylabel(self.water_param.currentText())
                ax.grid(True)

            elif method == "空间分布":
                ax = self.figure.add_subplot(111)
                im = ax.imshow(self.results['spatial_pattern'])
                self.figure.colorbar(im)
                ax.set_title("空间分布")

            else:  # 相关性分析
                ax = self.figure.add_subplot(111)
                ax.scatter(range(len(self.results['trend'])),
                           self.results['trend'])
                ax.set_title("相关性分析")
                ax.grid(True)

            self.canvas.draw()

        except Exception as e:
            logger.error(f"Error updating visualization: {str(e)}")
            QMessageBox.warning(self, "错误", f"更新可视化失败: {str(e)}")

    def updateResultsTable(self):
        """更新结果统计表格"""
        try:
            self.results_table.setRowCount(len(self.results['statistics']))
            self.results_table.setColumnCount(2)
            self.results_table.setHorizontalHeaderLabels(["指标", "值"])

            for i, (key, value) in enumerate(self.results['statistics'].items()):
                self.results_table.setItem(i, 0, QTableWidgetItem(key))
                self.results_table.setItem(i, 1, QTableWidgetItem(f"{value:.4f}"))

            self.results_table.resizeColumnsToContents()

        except Exception as e:
            logger.error(f"Error updating results table: {str(e)}")
            QMessageBox.warning(self, "错误", f"更新结果表格失败: {str(e)}")

    def handleError(self, error_message):
        """处理错误"""
        QMessageBox.warning(self, "错误", f"分析过程出错: {error_message}")
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.progress_bar.setValue(0)

    def exportResults(self):
        """导出分析结果"""
        if self.results is None:
            QMessageBox.warning(self, "警告", "没有可导出的结果")
            return

        try:
            file_name, _ = QFileDialog.getSaveFileName(
                self,
                "导出结果",
                "",
                "Excel files (*.xlsx);;CSV files (*.csv);;PDF files (*.pdf)"
            )

            if file_name:
                if file_name.endswith('.xlsx'):
                    self.exportToExcel(file_name)
                elif file_name.endswith('.csv'):
                    self.exportToCsv(file_name)
                elif file_name.endswith('.pdf'):
                    self.exportToPdf(file_name)

                QMessageBox.information(self, "完成", "结果导出成功")

        except Exception as e:
            logger.error(f"Error exporting results: {str(e)}")
            QMessageBox.warning(self, "错误", f"导出结果失败: {str(e)}")

    def exportToExcel(self, file_name):
        """导出到Excel文件"""
        try:
            writer = pd.ExcelWriter(file_name, engine='xlsxwriter')

            # 导出统计结果
            stats_df = pd.DataFrame(list(self.results['statistics'].items()),
                                    columns=['指标', '值'])
            stats_df.to_excel(writer, sheet_name='统计结果', index=False)

            # 导出趋势数据
            trend_df = pd.DataFrame({
                '时间': range(len(self.results['trend'])),
                '值': self.results['trend']
            })
            trend_df.to_excel(writer, sheet_name='趋势数据', index=False)

            writer.close()

        except Exception as e:
            logger.error(f"Error exporting to Excel: {str(e)}")
            raise

    def exportToCsv(self, file_name):
        """导出到CSV文件"""
        try:
            # 导出统计结果和趋势数据
            stats_df = pd.DataFrame(list(self.results['statistics'].items()),
                                    columns=['指标', '值'])
            trend_df = pd.DataFrame({
                '时间': range(len(self.results['trend'])),
                '值': self.results['trend']
            })

            # 合并数据
            with open(file_name, 'w', encoding='utf-8') as f:
                f.write("统计结果\n")
                stats_df.to_csv(f, index=False)
                f.write("\n趋势数据\n")
                trend_df.to_csv(f, index=False)

        except Exception as e:
            logger.error(f"Error exporting to CSV: {str(e)}")
            raise

    def exportToPdf(self, file_name):
        """导出到PDF文件"""
        try:
            from matplotlib.backends.backend_pdf import PdfPages

            with PdfPages(file_name) as pdf:
                # 导出统计表格
                fig_table = Figure(figsize=(8, 4))
                ax_table = fig_table.add_subplot(111)
                ax_table.axis('tight')
                ax_table.axis('off')
                table_data = [[k, f"{v:.4f}"] for k, v in self.results['statistics'].items()]
                table = ax_table.table(cellText=table_data,
                                       colLabels=['指标', '值'],
                                       cellLoc='center',
                                       loc='center')
                table.auto_set_font_size(False)
                table.set_fontsize(9)
                table.scale(1.2, 1.5)
                fig_table.suptitle("统计结果")
                pdf.savefig(fig_table)

                # 导出可视化图表
                pdf.savefig(self.figure)

        except Exception as e:
            logger.error(f"Error exporting to PDF: {str(e)}")
            raise

    def cleanup(self):
        """清理资源"""
        try:
            if hasattr(self, 'worker') and self.worker.isRunning():
                self.worker.terminate()
                self.worker.wait()

            # 清理图表资源
            if hasattr(self, 'figure'):
                self.figure.clear()

        except Exception as e:
            logger.error(f"Error during cleanup: {str(e)}")