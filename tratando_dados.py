import re
import matplotlib.pyplot as plt
import numpy as np
from collections import deque
import pandas as pd

def parse_sstf_log(log_file):
    """
    Analisa o log do SSTF e extrai as informações de setores e posições
    """
    requests = []  # Lista de requests na ordem que chegaram
    sstf_operations = []  # Lista de operações do SSTF na ordem executada
    request_sectors = set()  # Para rastrear quais setores foram solicitados
    
    with open(log_file, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            
            # Padrão para "Adicionado setor"
            add_match = re.match(r'\[SSTF\] Adicionado setor (\d+)(?: ao final)? \(pos atual da cabeça: (\d+)\)', line)
            if add_match:
                sector = int(add_match.group(1))
                current_pos = int(add_match.group(2))
                
                # Adiciona à lista de requests (ordem de chegada)
                requests.append({
                    'sector': sector,
                    'arrival_order': len(requests),
                    'line_num': line_num
                })
                request_sectors.add(sector)
                continue
            
            # Padrão para "Despachando setor"
            dispatch_match = re.match(r'\[SSTF\] Despachando setor (\d+) \(nova pos da cabeça: (\d+)\)', line)
            if dispatch_match:
                sector = int(dispatch_match.group(1))
                new_pos = int(dispatch_match.group(2))
                
                # Só adiciona operações para setores que foram realmente solicitados
                if sector in request_sectors:
                    sstf_operations.append({
                        'sector': sector,
                        'new_position': new_pos,
                        'execution_order': len(sstf_operations),
                        'line_num': line_num
                    })
                    # Remove do set para evitar duplicatas
                    request_sectors.remove(sector)
    
    return requests, sstf_operations

def simulate_fifo(requests, initial_position):
    """
    Simula o escalonamento FIFO
    """
    fifo_operations = []
    current_pos = initial_position
    total_distance = 0
    
    for i, request in enumerate(requests):
        sector = request['sector']
        distance = abs(sector - current_pos)
        total_distance += distance
        
        fifo_operations.append({
            'sector': sector,
            'old_position': current_pos,
            'new_position': sector,
            'distance': distance,
            'execution_order': i,
            'cumulative_distance': total_distance
        })
        
        current_pos = sector
    
    return fifo_operations, total_distance

def calculate_sstf_distance(sstf_operations, initial_position):
    """
    Calcula a distância total percorrida pelo SSTF
    """
    current_pos = initial_position
    total_distance = 0
    
    for i, operation in enumerate(sstf_operations):
        sector = operation['sector']
        distance = abs(sector - current_pos)
        total_distance += distance
        
        operation['old_position'] = current_pos
        operation['distance'] = distance
        operation['cumulative_distance'] = total_distance
        
        current_pos = operation['new_position']
    
    return sstf_operations, total_distance

def generate_graphs(requests, fifo_ops, sstf_ops, fifo_total, sstf_total):
    """
    Gera gráficos comparativos entre FIFO e SSTF
    """
    # Configurar estilo dos gráficos
    plt.style.use('default')
    fig = plt.figure(figsize=(16, 12))
    
    # Ajustar o número de operações para comparação
    min_ops = min(len(fifo_ops), len(sstf_ops))
    fifo_ops_adj = fifo_ops[:min_ops]
    sstf_ops_adj = sstf_ops[:min_ops]
    
    print(f"Comparando {min_ops} operações (FIFO: {len(fifo_ops)}, SSTF: {len(sstf_ops)})")
    
    # 1. Gráfico de movimento do disco ao longo do tempo
    plt.subplot(2, 2, 1)
    
    # FIFO
    fifo_positions = [op['old_position'] for op in fifo_ops_adj] + [fifo_ops_adj[-1]['new_position']]
    fifo_steps = list(range(len(fifo_positions)))
    plt.plot(fifo_steps, fifo_positions, 'b-o', label='FIFO', linewidth=2, markersize=3)
    
    # SSTF
    sstf_positions = [op['old_position'] for op in sstf_ops_adj] + [sstf_ops_adj[-1]['new_position']]
    sstf_steps = list(range(len(sstf_positions)))
    plt.plot(sstf_steps, sstf_positions, 'r-s', label='SSTF', linewidth=2, markersize=3)
    
    plt.xlabel('Número da Operação')
    plt.ylabel('Posição do Disco (Setor)')
    plt.title('Movimento da Cabeça do Disco')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # 2. Distância acumulada
    plt.subplot(2, 2, 2)
    
    fifo_cumulative = [op['cumulative_distance'] for op in fifo_ops_adj]
    sstf_cumulative = [op['cumulative_distance'] for op in sstf_ops_adj]
    
    plt.plot(range(1, len(fifo_cumulative) + 1), fifo_cumulative, 'b-o', label=f'FIFO (Total: {fifo_total:,})', linewidth=2, markersize=3)
    plt.plot(range(1, len(sstf_cumulative) + 1), sstf_cumulative, 'r-s', label=f'SSTF (Total: {sstf_total:,})', linewidth=2, markersize=3)
    
    plt.xlabel('Número da Operação')
    plt.ylabel('Distância Acumulada')
    plt.title('Distância Acumulada Percorrida')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # 3. Comparação de eficiência
    plt.subplot(2, 2, 3)
    
    algorithms = ['FIFO', 'SSTF']
    distances = [fifo_total, sstf_total]
    colors = ['blue', 'red']
    
    bars = plt.bar(algorithms, distances, color=colors, alpha=0.7)
    plt.ylabel('Distância Total Percorrida')
    plt.title('Comparação de Eficiência')
    
    # Adicionar valores nas barras
    for bar, distance in zip(bars, distances):
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height + height*0.01,
                f'{distance:,}', ha='center', va='bottom', fontweight='bold')
    
    # Calcular economia
    improvement = ((fifo_total - sstf_total) / fifo_total) * 100
    plt.text(0.5, max(distances) * 0.5, f'SSTF é {improvement:.1f}% mais eficiente', 
             ha='center', va='center', fontsize=12, fontweight='bold',
             bbox=dict(boxstyle="round,pad=0.3", facecolor="yellow", alpha=0.7))
    
    plt.grid(True, alpha=0.3)
    
    # 4. Resumo comparativo
    plt.subplot(2, 2, 4)
    plt.axis('off')
    
    # Calcular economia
    improvement = ((fifo_total - sstf_total) / fifo_total) * 100 if fifo_total > 0 else 0
    
    stats_text = "RESUMO COMPARATIVO\n"
    stats_text += "=" * 40 + "\n\n"
    stats_text += f"Requisições processadas: {len(requests)}\n"
    stats_text += f"Operações executadas: {len(requests)}\n"
    stats_text += "DISTÂNCIA TOTAL PERCORRIDA:\n"
    stats_text += f"FIFO: {fifo_total:,} setores\n"
    stats_text += f"SSTF: {sstf_total:,} setores\n\n"
    stats_text += f"ECONOMIA COM SSTF:\n"
    stats_text += f"{fifo_total - sstf_total:,} setores\n"
    stats_text += f"{improvement:.1f}% mais eficiente\n\n"
    stats_text += "SSTF demonstra significativa\n"
    stats_text += "redução no movimento do disco!"
    
    plt.text(0.05, 0.95, stats_text, transform=plt.gca().transAxes, 
             fontfamily='monospace', fontsize=11, verticalalignment='top',
             bbox=dict(boxstyle="round,pad=0.5", facecolor="lightblue", alpha=0.8))
    
    plt.tight_layout()
    plt.savefig('comparacao_fifo_sstf.png', dpi=300, bbox_inches='tight')
    plt.show()

def save_detailed_report(requests, fifo_ops, sstf_ops, fifo_total, sstf_total):
    """
    Salva um relatório detalhado em arquivo CSV
    """
    # Ajustar para o menor número de operações
    min_ops = min(len(fifo_ops), len(sstf_ops))
    
    # Criar DataFrame com comparação detalhada
    data = []
    for i in range(min_ops):
        data.append({
            'Operacao': i + 1,
            'Setor_Solicitado': requests[i]['sector'] if i < len(requests) else 'N/A',
            'FIFO_Setor_Atendido': fifo_ops[i]['sector'],
            'SSTF_Setor_Atendido': sstf_ops[i]['sector'],
            'FIFO_Distancia': fifo_ops[i]['distance'],
            'SSTF_Distancia': sstf_ops[i]['distance'],
            'FIFO_Posicao_Anterior': fifo_ops[i]['old_position'],
            'SSTF_Posicao_Anterior': sstf_ops[i]['old_position'],
            'FIFO_Acumulada': fifo_ops[i]['cumulative_distance'],
            'SSTF_Acumulada': sstf_ops[i]['cumulative_distance'],
            'Diferenca_Distancia': fifo_ops[i]['distance'] - sstf_ops[i]['distance']
        })
    
    df = pd.DataFrame(data)
    df.to_csv('relatorio_comparacao.csv', index=False)
    
    # Salvar resumo
    with open('resumo_analise.txt', 'w', encoding='utf-8') as f:
        f.write("RELATÓRIO DE ANÁLISE - FIFO vs SSTF\n")
        f.write("=" * 50 + "\n\n")
        f.write(f"Número total de requisições: {len(requests)}\n")
        f.write(f"Operações FIFO processadas: {len(fifo_ops)}\n")
        f.write(f"Operações SSTF processadas: {len(sstf_ops)}\n")
        f.write(f"Distância total FIFO: {fifo_total:,} setores\n")
        f.write(f"Distância total SSTF: {sstf_total:,} setores\n")
        f.write(f"Economia com SSTF: {fifo_total - sstf_total:,} setores\n")
        f.write(f"Percentual de melhoria: {((fifo_total - sstf_total) / fifo_total) * 100:.2f}%\n\n")
        
        f.write("ESTATÍSTICAS FIFO:\n")
        fifo_distances = [op['distance'] for op in fifo_ops]
        f.write(f"  Distância média por operação: {np.mean(fifo_distances):.2f}\n")
        f.write(f"  Distância máxima: {np.max(fifo_distances)}\n")
        f.write(f"  Distância mínima: {np.min(fifo_distances)}\n\n")
        
        f.write("ESTATÍSTICAS SSTF:\n")
        sstf_distances = [op['distance'] for op in sstf_ops]
        f.write(f"  Distância média por operação: {np.mean(sstf_distances):.2f}\n")
        f.write(f"  Distância máxima: {np.max(sstf_distances)}\n")
        f.write(f"  Distância mínima: {np.min(sstf_distances)}\n")

def main():
    log_file = 'results.log'
    
    print("Analisando logs do SSTF...")
    requests, sstf_operations = parse_sstf_log(log_file)
    
    print(f"Encontradas {len(requests)} requisições")
    print(f"Encontradas {len(sstf_operations)} operações SSTF")
    
    # Determinar posição inicial (primeira posição mencionada)
    initial_position = 1537720  # Primeira posição mencionada no log
    
    print(f"Simulando FIFO com posição inicial: {initial_position}")
    fifo_operations, fifo_total = simulate_fifo(requests, initial_position)
    
    print("Calculando distâncias do SSTF...")
    sstf_operations, sstf_total = calculate_sstf_distance(sstf_operations, initial_position)
    
    print(f"\nResultados:")
    print(f"FIFO - Distância total: {fifo_total:,} setores")
    print(f"SSTF - Distância total: {sstf_total:,} setores")
    print(f"Economia com SSTF: {fifo_total - sstf_total:,} setores ({((fifo_total - sstf_total) / fifo_total) * 100:.2f}%)")
    
    print("\nGerando gráficos...")
    generate_graphs(requests, fifo_operations, sstf_operations, fifo_total, sstf_total)
    
    print("Salvando relatório detalhado...")
    save_detailed_report(requests, fifo_operations, sstf_operations, fifo_total, sstf_total)
    
    print("\nAnálise concluída!")
    print("Arquivos gerados:")
    print("- comparacao_fifo_sstf.png (gráficos comparativos)")
    print("- relatorio_comparacao.csv (dados detalhados)")
    print("- resumo_analise.txt (resumo da análise)")

if __name__ == "__main__":
    main()
