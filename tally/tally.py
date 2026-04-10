import time
import enum
from obswebsocket import obsws, events, requests
import serial

Scene = "Randy Front"
Ip = '192.168.1.4'
Port = 4455
Secret = 'Secret'

Device = '/dev/ttyUSB0'
Baudrate = 115200

print('Waiting...')
time.sleep(10)
print('Initializing...')

client = obsws(Ip, Port, Secret)
tally = serial.Serial(Device, Baudrate, timeout=1)

class TallyState(enum.Enum):
  Idle = 'idle'
  Preview = 'preview'
  Program = 'program'

state = TallyState.Idle

def update():
  match state:
    case TallyState.Program:
      cmd = 'R'
    case TallyState.Preview:
      cmd = 'G'
    case TallyState.Idle:
      cmd = 'K'
  tally.write(bytes(cmd, 'utf-8'))

def on_preview(message):
  scene = message.getSceneName()
  selected = scene == Scene
#  print(f"Preview: {selected}")
  global state
  if state == TallyState.Idle and selected:
    state = TallyState.Preview
    update()
  elif state == TallyState.Preview and not selected:
    state = TallyState.Idle
    update()

def on_program(message):
  scene = message.getSceneName()
  selected = scene == Scene
#  print(f"Program: {selected}")
  global state
  if selected:
    state = TallyState.Program
    update()
  elif state == TallyState.Program:
    state = TallyState.Preview
    update()

client.register(on_program, events.CurrentProgramSceneChanged)
client.register(on_preview, events.CurrentPreviewSceneChanged)
client.connect()

if client.call(requests.GetCurrentProgramScene()).getSceneName() == Scene:
  state = TallyState.Program
elif client.call(requests.GetCurrentPreviewScene()).getSceneName() == Scene:
  state = TallyState.Preview
else:
  state = TallyState.Idle
print('Read state:', state)

update()

print('Initialization complete')
print('Looping... (ctrl+c to exit)')

try:
  while True:
    time.sleep(5)
#    print(state)
except KeyboardInterrupt:
  pass

client.disconnect
jared@Dicaffeine-slim:~/tally $
