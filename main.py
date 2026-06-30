from pybricks import ev3brick as brick
from pybricks.ev3devices import Motor
from pybricks.parameters import Port
import struct
import time 


left_motor = Motor(Port.A)   
right_motor = Motor(Port.D)  


motor_b = None
motor_c = None
modo_atual = "Wait"


TAMANHO_ENGRENAGEM = 24  
TOTAL_DENTES_CREMALHEIRA = 22  
LIFT_POWER = int(1200 / TAMANHO_ENGRENAGEM)


forward = 0
steering = 0
aux_speed = 0 

ultimo_check_porta = 0
INTERVALO_CHECK = 1.5 

def verificar_portas():
    global modo_atual, motor_b, motor_c
    

    tem_b = False
    try:
        teste_b = Motor(Port.B)
        tem_b = True
    except Exception:
        tem_b = False

    tem_c = False
    try:
        teste_c = Motor(Port.C)
        tem_c = True
    except Exception:
        tem_c = False

    if tem_b and tem_c:
        if modo_atual != "GARRA":
            motor_b = teste_b
            motor_c = teste_c
            modo_atual = "GARRA"
            
    elif tem_c and not tem_b:
        if modo_atual != "ELEVADOR":
            motor_b = None
            motor_c = teste_c
            motor_c.reset_angle(0)
            modo_atual = "ELEVADOR"
 

infile_path = "/dev/input/event3"
in_file = open(infile_path, "rb")

FORMAT = 'llHHI'    
EVENT_SIZE = struct.calcsize(FORMAT)
event = in_file.read(EVENT_SIZE)


verificar_portas()

while event:
    (tv_sec, tv_usec, ev_type, code, value) = struct.unpack(FORMAT, event)

    tempo_agora = time.time()
    if tempo_agora - ultimo_check_porta > INTERVALO_CHECK:
        verificar_portas()
        ultimo_check_porta = tempo_agora

    if ev_type == 1:
        if code == 304:    # R3 para Cima
            forward = 100 if value == 1 else 0
        elif code == 306:  # R3 para Baixo
            forward = -100 if value == 1 else 0

    elif ev_type == 3:
        if code == 16:     # L3: Direção (Eixo Horizontal)
            if value == -1:    steering = -50  
            elif value == 1:   steering = 50   
            elif value == 0:   steering = 0

        elif code == 1:    # D-PAD: Controle Auxiliar (Eixo Vertical)
            if value == 0:      # D-Pad para Cima
                aux_speed = 100
            elif value == 255:  # D-Pad para Baixo
                aux_speed = -100
            elif value == 128:  # Soltou o D-Pad
                aux_speed = 0


    left_motor.dc(forward + steering)
    right_motor.0dc(forward - steering)

    try:
        if modo_atual == "ELEVADOR" and motor_c:

            forca_elevador = LIFT_POWER if aux_speed > 0 else -LIFT_POWER
            if aux_speed == 0: forca_elevador = 0

            angulo_atual = motor_c.angle()
            dentes_percorridos = (angulo_atual * TAMANHO_ENGRENAGEM) / 360.0

            if dentes_percorridos >= TOTAL_DENTES_CREMALHEIRA and forca_elevador > 0:
                motor_c.stop()
            elif dentes_percorridos <= 0 and forca_elevador < 0:
                motor_c.stop()
            elif forca_elevador != 0:
                motor_c.dc(forca_elevador)
            else:
                motor_c.stop()

        elif modo_atual == "GARRA" and motor_b and motor_c:
            # No modo garra, usamos a força total do aux_speed (100 ou -100)
            # Motor B gira regular e Motor C gira invertido para as garras abrirem/fecharem juntas
            if aux_speed != 0:
                motor_b.dc(aux_speed)
                motor_c.dc(-aux_speed) 
            else:
                motor_b.stop()
                motor_c.stop()
                
    except Exception:
        # Se você puxar o cabo exatamente no milissegundo em que o motor está girando,
        # esse 'except' impede o programa de crashar e espera a próxima checagem de 1.5s
        pass

    # Lê o próximo evento do controle
    event = in_file.read(EVENT_SIZE)

in_file.close()