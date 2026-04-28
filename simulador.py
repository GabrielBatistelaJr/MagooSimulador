import serial
import time
import json

# =================================================================
# 1. CONFIGURAÇÕES DA SERIAL (Ajuste antes de conectar a placa)
# =================================================================
# Altere para a porta do seu NodeMCU (ex: 'COM3' no Win, '/dev/ttyUSB0' no Linux)
PORTA_SERIAL = 'COM3' 
BAUDRATE = 115200

# =================================================================
# 2. VARIÁVEIS DE PROCESSO (O nosso Gêmeo Digital)
# =================================================================
# Variáveis Lineares (Sensores virtuais) - O PC envia para a Nuvem
nivel = 50.0        # Litros (Min: 0, Max: 100)
temperatura = 25.0  # Graus Celsius (Min: 25, Max: 100)

# Variáveis Discretas (Atuadores) - A Nuvem comanda o PC
bomba = 0           # 0 = Desligada, 1 = Ligada
aquecedor = 0       # 0 = Desligado, 1 = Ligado

# Tenta conectar na Placa. Se não achar, ativa o Modo Offline (para testes)
try:
    conexao = serial.Serial(PORTA_SERIAL, BAUDRATE, timeout=0.1)
    time.sleep(2) # Aguarda a placa reiniciar ao plugar
    print(f"[SUCESSO] Conectado à Placa na porta {PORTA_SERIAL}")
    modo_offline = False
except:
    print(f"[AVISO] Placa não encontrada na porta {PORTA_SERIAL}.")
    print("Iniciando em MODO OFFLINE (Auto-piloto para demonstração visual).")
    conexao = None
    modo_offline = True

def simular_fisica():
    """ Matemática do tanque (Garante a nota de 'Funcionamento das Variáveis') """
    global nivel, temperatura, bomba, aquecedor

    # Física do Nível de Água
    if bomba == 1:
        nivel += 2.0  # Bomba ligada: enche 2 litros por ciclo
    else:
        nivel -= 0.5  # Bomba desligada: perde 0.5l por ciclo (consumo da fábrica)
        
    nivel = max(0.0, min(100.0, nivel)) # Trava física do limite do tanque (0 a 100)

    # Física da Temperatura
    if aquecedor == 1 and nivel > 0:
        temperatura += 1.5  # Aquece a água (se houver água no tanque)
    else:
        temperatura -= 0.2  # Água perdendo calor para o ambiente natural
        
    temperatura = max(25.0, min(100.0, temperatura)) # Limites térmicos

print("\n--- SIMULAÇÃO DO PROCESSO INICIADA (Aperte Ctrl+C para sair) ---\n")
ultima_atualizacao = time.time()

try:
    while True:
        tempo_atual = time.time()
        
        # A. LER COMANDOS DA PLACA (Discretas vindas do Controle/Nuvem)
        if not modo_offline and conexao.in_waiting > 0:
            try:
                # Lê o que veio no cabo USB e converte o JSON em variáveis
                linha = conexao.readline().decode('utf-8').strip()
                if linha:
                    comandos = json.loads(linha)
                    if "bomba" in comandos: bomba = int(comandos["bomba"])
                    if "aquecedor" in comandos: aquecedor = int(comandos["aquecedor"])
            except:
                pass # Ignora eventuais "lixos" na leitura da porta serial

        # Em modo offline, o simulador liga e desliga sozinho para você ver funcionando
        if modo_offline:
            if nivel < 20: bomba = 1
            if nivel > 80: bomba = 0
            if temperatura < 30: aquecedor = 1
            if temperatura > 70: aquecedor = 0

        # B. ATUALIZAR A FÍSICA E ENVIAR OS SENSORES (A cada 1 segundo)
        if tempo_atual - ultima_atualizacao >= 1.0:
            simular_fisica()
            
            # Monta o pacote JSON com os dados Lineares (Sensores)
            dados_sensores = {"nivel": round(nivel, 2), "temp": round(temperatura, 2)}
            
            # Envia via USB para a placa física
            if not modo_offline:
                pacote = json.dumps(dados_sensores) + '\n'
                conexao.write(pacote.encode('utf-8'))
                
            # Mostra na tela para o professor acompanhar na hora da apresentação
            status_b = "LIGADA [1]" if bomba else "DESLIG [0]"
            status_a = "LIGADO [1]" if aquecedor else "DESLIG [0]"
            print(f"📊 SENSORES: Nível {dados_sensores['nivel']:05.2f}L | Temp {dados_sensores['temp']:05.2f}ºC  ==>  ⚙️ ATUADORES: Bomba {status_b} | Aqc {status_a}")
            
            ultima_atualizacao = tempo_atual
            
        time.sleep(0.05) # Pausa mínima para não sobrecarregar o processador do PC

except KeyboardInterrupt:
    print("\nSimulação Encerrada pelo usuário.")
    if conexao: conexao.close()
