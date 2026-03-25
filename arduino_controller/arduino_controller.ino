/*
  Translation Stage Controller — Arduino Sketch
  
  Controls two stepper motors (X and Y axes) via serial commands from a
  Python host program. Uses a non-blocking state machine so both axes
  can move simultaneously (diagonal movement).

  Pin assignments:
    Bottom actuator (Y axis): directionPinB = 2, stepPinB = 3
    Top actuator    (X axis): directionPinT = 5, stepPinT = 6

  Serial protocol (9600 baud, single ASCII bytes):
    'W' → Start Y+   'S' → Start Y-   'w'/'s' → Stop Y
    'D' → Start X+   'A' → Start X-   'd'/'a' → Stop X
    '+' → Speed up    '-' → Speed down
    '!' → Emergency stop (halt both axes)
*/

#define directionPinB 2
#define stepPinB 3
#define directionPinT 5
#define stepPinT 6

// State
bool moveX = false;
bool moveY = false;
bool dirX = true;   // true = HIGH (positive direction)
bool dirY = true;   // true = HIGH (positive direction)

long stepDelay = 3000;          // microseconds between steps
const long stepDelayMin = 500;
const long stepDelayMax = 10000;
const long stepDelayIncrement = 500;

void setup() {
  pinMode(directionPinB, OUTPUT);
  pinMode(stepPinB, OUTPUT);
  pinMode(directionPinT, OUTPUT);
  pinMode(stepPinT, OUTPUT);

  digitalWrite(directionPinB, LOW);
  digitalWrite(directionPinT, LOW);
  digitalWrite(stepPinB, LOW);
  digitalWrite(stepPinT, LOW);

  Serial.begin(9600);
}

void loop() {
  // --- Process all available serial commands ---
  while (Serial.available() > 0) {
    char cmd = Serial.read();
    switch (cmd) {
      // Y axis (bottom actuator)
      case 'W':
        dirY = true;
        moveY = true;
        break;
      case 'S':
        dirY = false;
        moveY = true;
        break;
      case 'w':
      case 's':
        moveY = false;
        break;

      // X axis (top actuator)
      case 'D':
        dirX = true;
        moveX = true;
        break;
      case 'A':
        dirX = false;
        moveX = true;
        break;
      case 'd':
      case 'a':
        moveX = false;
        break;

      // Speed control
      case '+':
        stepDelay -= stepDelayIncrement;
        if (stepDelay < stepDelayMin) stepDelay = stepDelayMin;
        break;
      case '-':
        stepDelay += stepDelayIncrement;
        if (stepDelay > stepDelayMax) stepDelay = stepDelayMax;
        break;

      // Emergency stop
      case '!':
        moveX = false;
        moveY = false;
        break;
    }
  }

  // --- Step active axes ---
  if (moveX) {
    digitalWrite(directionPinT, dirX ? HIGH : LOW);
    digitalWrite(stepPinT, HIGH);
  }
  if (moveY) {
    digitalWrite(directionPinB, dirY ? HIGH : LOW);
    digitalWrite(stepPinB, HIGH);
  }

  if (moveX || moveY) {
    delayMicroseconds(50);  // minimum pulse width for stepper driver

    if (moveX) digitalWrite(stepPinT, LOW);
    if (moveY) digitalWrite(stepPinB, LOW);

    delayMicroseconds(stepDelay);
  }
}
