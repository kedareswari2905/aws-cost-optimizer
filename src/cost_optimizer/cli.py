import click
import json
from rich.console import Console
from rich.table import Table
from .analyzers import AWSCostAnalyzer
from .reporters import HTMLReporter

console = Console()

@click.group()
def cli():
    """AWS Cost Optimizer - Find savings in your AWS account"""
    pass

@cli.command()
@click.option('--region', default='us-east-1', help='AWS region')
@click.option('--output', type=click.Choice(['json', 'html', 'console']), default='console')
@click.option('--output-file', default='cost-report', help='Output filename')
def analyze(region, output, output_file):
    """Run full cost analysis"""
    console.print(f"[bold blue]Starting AWS Cost Analysis in {region}...[/bold blue]\n")
    
    try:
        analyzer = AWSCostAnalyzer(region=region)
        findings = analyzer.run_full_analysis()
        
        if output == 'console':
            display_console_report(findings)
        elif output == 'json':
            filename = f'{output_file}.json'
            with open(filename, 'w') as f:
                json.dump(findings, f, indent=2)
            console.print(f"\n[green]✓ Report saved to {filename}[/green]")
        elif output == 'html':
            reporter = HTMLReporter()
            filename = f'{output_file}.html'
            reporter.generate_report(findings, filename)
            console.print(f"\n[green]✓ Report saved to {filename}[/green]")
            
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        console.print("\n[yellow]Make sure AWS credentials are configured:[/yellow]")
        console.print("  aws configure")

def display_console_report(findings):
    """Display findings in console"""
    summary = findings['summary']
    
    summary_table = Table(title="💰 Cost Optimization Summary", show_header=False, title_style="bold magenta")
    summary_table.add_column("Metric", style="cyan", width=30)
    summary_table.add_column("Value", style="green", width=20)
    
    summary_table.add_row("Total Findings", str(summary['total_findings']))
    summary_table.add_row("Monthly Savings", f"${summary['total_potential_monthly_savings']:.2f}")
    summary_table.add_row("Annual Savings", f"${summary['total_potential_annual_savings']:.2f}")
    summary_table.add_row("Region", summary['region'])
    
    console.print(summary_table)
    console.print()
    
    for category, items in findings.items():
        if category == 'summary' or not items:
            continue
            
        title = category.replace('_', ' ').title()
        table = Table(title=f"📊 {title}", title_style="bold blue")
        
        if items:
            for key in items[0].keys():
                table.add_column(key.replace('_', ' ').title(), overflow="fold")
            
            for item in items:
                table.add_row(*[str(v) for v in item.values()])
            
            console.print(table)
            console.print()

if __name__ == '__main__':
    cli()
