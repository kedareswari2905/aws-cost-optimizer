from typing import Dict

class HTMLReporter:
    def generate_report(self, findings: Dict, output_file: str):
        """Generate HTML report"""
        summary = findings['summary']
        
        html = f"""<!DOCTYPE html>
<html>
<head>
    <title>AWS Cost Optimization Report</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif; 
               margin: 40px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; 
                     padding: 40px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        h1 {{ color: #1976d2; margin-bottom: 10px; }}
        .summary {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                   color: white; padding: 30px; border-radius: 8px; margin: 20px 0; }}
        .savings {{ font-size: 48px; font-weight: bold; margin: 20px 0; }}
        .metric {{ display: inline-block; margin: 10px 30px 10px 0; }}
        .metric-label {{ font-size: 14px; opacity: 0.9; }}
        .metric-value {{ font-size: 24px; font-weight: bold; }}
        table {{ width: 100%; border-collapse: collapse; margin: 30px 0; 
                background: white; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
        th {{ background: #1976d2; color: white; padding: 15px; text-align: left; 
             font-weight: 600; }}
        td {{ padding: 12px 15px; border-bottom: 1px solid #e0e0e0; }}
        tr:hover {{ background: #f5f5f5; }}
        h2 {{ color: #1976d2; margin-top: 40px; padding-bottom: 10px; 
             border-bottom: 2px solid #1976d2; }}
        .badge {{ background: #4caf50; color: white; padding: 4px 12px; 
                 border-radius: 12px; font-size: 12px; font-weight: bold; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>💰 AWS Cost Optimization Report</h1>
        <p style="color: #666;">Analysis Date: {summary['analysis_date']}</p>
        
        <div class="summary">
            <div class="metric">
                <div class="metric-label">Total Opportunities</div>
                <div class="metric-value">{summary['total_findings']}</div>
            </div>
            <div class="metric">
                <div class="metric-label">Region</div>
                <div class="metric-value">{summary['region']}</div>
            </div>
            <div style="clear: both; margin: 30px 0;">
                <div class="metric-label">Potential Monthly Savings</div>
                <div class="savings">${summary['total_potential_monthly_savings']:.2f}</div>
            </div>
            <div>
                <div class="metric-label">Potential Annual Savings</div>
                <div class="savings">${summary['total_potential_annual_savings']:.2f}</div>
            </div>
        </div>
"""
        
        for category, items in findings.items():
            if category == 'summary' or not items:
                continue
            
            html += f'<h2>{category.replace("_", " ").title()} <span class="badge">{len(items)} found</span></h2>'
            html += '<table><tr>'
            
            for key in items[0].keys():
                html += f'<th>{key.replace("_", " ").title()}</th>'
            html += '</tr>'
            
            for item in items:
                html += '<tr>'
                for value in item.values():
                    html += f'<td>{value}</td>'
                html += '</tr>'
            
            html += '</table>'
        
        html += '''
    </div>
</body>
</html>
'''
        
        with open(output_file, 'w') as f:
            f.write(html)
