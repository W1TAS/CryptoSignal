"""
Report Service - PDF and CSV Generation
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
import os
import csv
from datetime import datetime
from typing import List, Dict, Any

from models import Report, Portfolio, Strategy

class ReportGenerator:
    def __init__(self, output_dir: str = "reports"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate_performance_report(self, portfolio: Portfolio, portfolio_data: Dict) -> Report:
        # Simplified PDF generation for brevity, ensuring no Cyrillic issues
        report_id = f"PERF-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        filename = f"{report_id}.pdf"
        filepath = os.path.join(self.output_dir, filename)

        doc = SimpleDocTemplate(filepath, pagesize=A4)
        story = []
        styles = getSampleStyleSheet()

        story.append(Paragraph("CryptoSignal Pro Portfolio Report", styles['Heading1']))
        story.append(Spacer(1, 0.2*inch))
        story.append(Paragraph(f"Date: {datetime.now().strftime('%Y-%m-%d')}", styles['Normal']))
        story.append(Spacer(1, 0.2*inch))

        # Summary
        story.append(Paragraph("Portfolio Summary", styles['Heading2']))
        val = portfolio_data.get('total_value', 0)
        cost = portfolio_data.get('total_cost', 0)
        pnl = portfolio_data.get('total_pnl', 0)

        data = [
            ['Metric', 'Value'],
            ['Total Value', f"${val:,.2f}"],
            ['Total Cost', f"${cost:,.2f}"],
            ['P&L', f"${pnl:,.2f}"],
        ]
        t = Table(data)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.grey),
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('GRID', (0,0), (-1,-1), 1, colors.black)
        ]))
        story.append(t)
        story.append(Spacer(1, 0.2*inch))

        # Holdings
        story.append(Paragraph("Holdings", styles['Heading2']))
        h_data = [['Symbol', 'Qty', 'Price', 'Value']]
        for h in portfolio_data.get('holdings', []):
            h_data.append([
                h['symbol'],
                f"{h['quantity']:.4f}",
                f"${h['current_price']:.2f}",
                f"${h['current_value']:.2f}"
            ])

        t2 = Table(h_data)
        t2.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.grey)
        ]))
        story.append(t2)

        doc.build(story)

        return Report(
            id=report_id,
            title="Portfolio Report",
            created_at=datetime.now(),
            content=portfolio_data,
            report_type="performance",
            file_path=filename
        )

    def generate_analysis_report(self, predictions, analytics_data) -> Report:
        # Dummy PDF for analysis
        report_id = f"ANAL-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        filename = f"{report_id}.pdf"
        filepath = os.path.join(self.output_dir, filename)
        doc = SimpleDocTemplate(filepath, pagesize=A4)
        doc.build([Paragraph("Analysis Report (English)", getSampleStyleSheet()['Normal'])])
        return Report(report_id, "Analysis Report", datetime.now(), {}, "analysis", filename)

    def generate_strategy_report(self, strategy) -> Report:
        # Dummy PDF for strategy
        report_id = f"STRAT-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        filename = f"{report_id}.pdf"
        filepath = os.path.join(self.output_dir, filename)
        doc = SimpleDocTemplate(filepath, pagesize=A4)
        doc.build([Paragraph(f"Strategy Report: {strategy.name}", getSampleStyleSheet()['Normal'])])
        return Report(report_id, "Strategy Report", datetime.now(), {}, "strategy", filename)

    def export_to_csv(self, data: Dict, report_type: str = "portfolio") -> str:
        """Export to CSV (Robust alternative to Excel)"""
        timestamp = datetime.now().strftime('%Y%m%d-%H%M%S')
        filename = f"{report_type}_{timestamp}.csv"
        filepath = os.path.join(self.output_dir, filename)

        def get_val(obj, key, default=None):
            if isinstance(obj, dict):
                return obj.get(key, default)
            return getattr(obj, key, default)

        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)

            writer.writerow(["CryptoSignal Pro Report"])
            writer.writerow([f"Generated: {datetime.now().isoformat()}"])
            writer.writerow([])

            if report_type == "portfolio":
                # Summary Section
                writer.writerow(["--- PORTFOLIO SUMMARY ---"])
                writer.writerow(["Metric", "Value"])
                writer.writerow(["Total Value", f"${get_val(data, 'total_value', 0):.2f}"])
                writer.writerow(["Total Cost", f"${get_val(data, 'total_cost', 0):.2f}"])
                writer.writerow(["Total P&L", f"${get_val(data, 'total_pnl', 0):.2f}"])
                writer.writerow([])

                # Holdings Section
                writer.writerow(["--- HOLDINGS ---"])
                headers = ['Symbol', 'Name', 'Quantity', 'Avg Price', 'Current Price', 'Value', 'P&L', 'P&L %']
                writer.writerow(headers)

                holdings = get_val(data, 'holdings', [])
                for h in holdings:
                    writer.writerow([
                        get_val(h, 'symbol'),
                        get_val(h, 'name'),
                        get_val(h, 'quantity'),
                        get_val(h, 'average_price'),
                        get_val(h, 'current_price'),
                        get_val(h, 'current_value'),
                        get_val(h, 'pnl'),
                        get_val(h, 'pnl_percent')
                    ])
                writer.writerow([])

                # Recommendations
                writer.writerow(["--- RECOMMENDATIONS ---"])
                writer.writerow(["Type", "Message"])
                if len(holdings) < 3:
                    writer.writerow(["Risk", "Low diversification detected."])
                writer.writerow(["General", "Review your stop-loss settings."])

            elif report_type == "strategies":
                writer.writerow(["--- STRATEGIES ---"])
                headers = ['ID', 'Name', 'Return YTD', 'Sharpe', 'Drawdown', 'Status']
                writer.writerow(headers)
                for s in get_val(data, 'strategies', []):
                    writer.writerow([
                        get_val(s, 'id'),
                        get_val(s, 'name'),
                        get_val(s, 'return_ytd'),
                        get_val(s, 'sharpe_ratio'),
                        get_val(s, 'max_drawdown'),
                        get_val(s, 'status')
                    ])

        return filename