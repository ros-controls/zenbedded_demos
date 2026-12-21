# Diff drive wiring

WeAct Black Pill STM32F411CE on a breadboard, two Cytron MD10C drivers, two Pololu #4755 gearmotors, a VL53L0X and a GY-87 IMU board.

![Breadboard view](breadboard.png)

Files:

- `breadboard.fzz`: Fritzing 0.9.6 sketch of the breadboard. Breadboard view only. Schematic and PCB views show ratsnest lines.
- `breadboard.svg` / `.png`: breadboard view exported by Fritzing.
- `gen_breadboard.py`: writes `breadboard.fzz`. Rerun the commands in its header after a change.
- `wiring_common.py`: signal map (`PINS`), wire colours and the stand-in parts. Both generators use it. To move a signal, edit `PINS` and rerun both generators.

See [Breadboard layout](#breadboard-layout) for hole positions. All boxes other than the Black Pill are labelled stand-ins.

## Power

| From | To | Wire | Notes |
|---|---|---|---|
| Laptop USB | Black Pill USB-C | USB cable | Powers the MCU and carries CDC-ECM. |
| 12 V supply + | Left MD10C POWER+ | red | |
| 12 V supply + | Right MD10C POWER+ | red | |
| 12 V supply − | Left MD10C POWER− | black | |
| 12 V supply − | Right MD10C POWER− | black | |
| 12 V supply − | Black Pill GND | black | Common ground. One wire, no motor current. |

The 12 V supply only feeds the MD10C POWER terminals. Never connect it to the Black Pill 5V or 3V3 pins, and never feed motor current through USB.

## Motor drivers: Cytron MD10C Rev 3.0

Set up both drivers the same way. Values are from the manual, `docs/datasheets/cytron_md10c.pdf`.

- Power: set the supply select to **board supply**. The MD10C then runs its logic from the 12 V on POWER+ and POWER−. Leave VIN unconnected.
- Control: one 3-wire cable per driver into the input header. Pin 1 GND, pin 2 PWM, pin 3 DIR.
- Motor: MA and MB to the motor's red and black leads.
- Mode: sign-magnitude. PWM sets the speed, DIR the direction. The firmware sends 20 kHz, the MD10C maximum.
- Logic levels: high is 3 V to 5.5 V, low is 0 V to 0.5 V. The Black Pill's 3.3 V outputs fit.

| PWM | DIR | Output A | Output B |
|---|---|---|---|
| Low | any | Low | Low |
| High | Low | High | Low |
| High | High | Low | High |

With PWM low both outputs are low, so the motor brakes. The 10 kΩ pull-downs keep it there while the Black Pill resets.

## Left motor

| Black Pill | Device pin | Wire | Notes |
|---|---|---|---|
| PA8 | Left MD10C PWM | orange | Input header pin 2. TIM1_CH1, 20 kHz |
| PB0 | Left MD10C DIR | purple | Input header pin 3. GPIO |
| GND | Left MD10C GND | black | Input header pin 1 |
| PA8 | 10 kΩ to GND | – | Pull-down, keeps the motor off during reset |
| PB6 | Left encoder A | yellow | TIM4_CH1 |
| PB7 | Left encoder B | white | TIM4_CH2 |
| 5V | Left encoder Vcc | blue | |
| GND | Left encoder GND | green | |
| – | Left MD10C MA → motor M1 | red | Motor power lead |
| – | Left MD10C MB → motor M2 | black | Motor power lead |

## Right motor

| Black Pill | Device pin | Wire | Notes |
|---|---|---|---|
| PB1 | Right MD10C PWM | orange | Input header pin 2. TIM3_CH4, 20 kHz |
| PB12 | Right MD10C DIR | purple | Input header pin 3. GPIO |
| GND | Right MD10C GND | black | Input header pin 1 |
| PB1 | 10 kΩ to GND | – | Pull-down, keeps the motor off during reset |
| PA15 | Right encoder A | yellow | TIM2_CH1 |
| PB3 | Right encoder B | white | TIM2_CH2 |
| 5V | Right encoder Vcc | blue | |
| GND | Right encoder GND | green | |
| – | Right MD10C MA → motor M1 | red | Motor power lead |
| – | Right MD10C MB → motor M2 | black | Motor power lead |

The right motor is mirrored. Wire it the same way as the left one. Firmware Kconfig options invert its encoder and direction.

To run with the left motor only, build with `-DCONFIG_GEARMOTOR_RIGHT_MOTOR_ENABLE=n`. The right PWM then stays low and the right encoder is still read.

The encoder colours are the Pololu cable colours. Motor leads: red and black.

## VL53L0X (I2C1, address 0x29)

| Black Pill | Device pin | Wire | Notes |
|---|---|---|---|
| 3V3 | VIN | red | |
| GND | GND | black | |
| PB8 | SCL | brown | I2C1 SCL |
| PB9 | SDA | grey | I2C1 SDA |
| – | GPIO1, XSHUT | – | Not connected |

## IMU: GY-87

The GY-87 carries an MPU6050 (gyro and accelerometer, 0x68), an HMC5883L compass (0x1E) and a BMP180 barometer (0x77). It shares I2C1 with the VL53L0X.
The diagrams label its pins VCC and INT. On the board they are VCC_IN and INTA.

| Black Pill | GY-87 pin | Wire | Notes |
|---|---|---|---|
| 3V3 | VCC_IN | red | Goes through the board's 3.3 V regulator. All three chips run down to about 2.4 V. |
| GND | GND | black | |
| PB8 | SCL | brown | Shared with VL53L0X |
| PB9 | SDA | grey | Shared with VL53L0X |
| PB13 | INTA | pink | MPU6050 interrupt. Optional, the firmware polls. |
| – | 3.3V, FSYNC, DRDY | – | Not connected |

The compass and barometer need no extra wires: they are on the same I2C lines.
The firmware only reads the MPU6050. The compass is not used yet. To use it later:

- Run an I2C scan first. Many GY-87 clones carry a QMC5883L (0x0D) instead of the HMC5883L (0x1E). They need different drivers.
- The compass sits behind the MPU6050's auxiliary I2C port. It only appears on the main bus after the MPU6050 is put in bypass mode: clear `I2C_MST_EN` in `USER_CTRL` (0x6A) and set `I2C_BYPASS_EN` in `INT_PIN_CFG` (0x37).
- Motor magnets and currents distort it. Calibrate it after mounting.

Most breakouts carry their own I2C pull-ups. Check that the combined pull-up is not below about 2 kΩ.

## Notes

- The encoder needs at least 3.5 V, so it runs from the 5V pin (USB VBUS). 3V3 is too low. It powers up and down with the MCU.
- Encoder outputs swing to 5 V. PB6, PB7, PA15 and PB3 are 5 V tolerant (FT). FT pins only tolerate 5 V while the MCU is powered.
- PA15 and PB3 are JTAG pins. They are free because debug is SWD only.
- The MD10C needs at least 3 V for logic high. The F411 drives about 2.9 V or more at 8 mA, and the MD10C input draws far less, so it stays close to 3.3 V. A 74AHCT125 buffer is the fallback if a driver ignores the signal.
- Put a 10 kΩ pull-down from each PWM pin (PA8, PB1) to GND, so the motors stay off while the MCU resets.
- All grounds meet at the Black Pill GND: both MD10C logic GNDs, both encoders, the sensors and the 12 V supply negative.
- Keep clear of PA0, PB5, PA6/PA7, PA9/PA10, PC13 and PB2. PA11/PA12 are USB. PA13/PA14 are SWD for the ST-Link.

## Breadboard sketch

```
                        [ 12 V supply ]
                         +12V      GND
                          |         |
        +-----------------+----+----+-------------------+
        |                      |    |                   |
 [ MD10C LEFT ]               (GND)              [ MD10C RIGHT ]
  POWER+ POWER-                 |                 POWER+ POWER-
  PWM  <- PA8        +----------+----------+        PWM  <- PB1
  DIR  <- PB0        |  Black Pill F411CE  |        DIR  <- PB12
  GND  -> GND        |  USB-C -> laptop    |        GND  -> GND
  MA MB              +---------------------+        MA MB
   |  |                                              |  |
 [ Pololu LEFT ]                                   [ Pololu RIGHT ]
  M1 M2  GND VCC  A   B                             M1 M2  GND VCC  A    B
         GND 5V  PB6 PB7                                   GND 5V  PA15 PB3

 [ VL53L0X ]  VIN=3V3  GND  SCL=PB8  SDA=PB9
 [ GY-87 ]    VCC_IN=3V3  GND  SCL=PB8  SDA=PB9  INTA=PB13 (optional)
```

## Breadboard layout

Same signals as above, on a solderless breadboard. The picture at the top shows it. Devices sit above and below the board, each next to the pins it uses.

### Board

- Fritzing core breadboard "RSR 03MB102": 830 points, 63 columns, rows A–J, four power rails. About 165 × 53 mm.
- Holes are named row then column: `J10` is row J, column 10. Rows A–E and F–J are separate 5-hole strips per column.
- Rails: Z and Y along the top, X and W along the bottom. Rail holes run from column 3 to 61 and skip every sixth column (8, 14, …, 56).

| Rail | Marking | Net | Fed from |
|---|---|---|---|
| Z (top, outer) | blue − | GND | J11 (Black Pill GND) |
| Y (top, inner) | red + | 5V | J12 (Black Pill 5V) |
| X (bottom, inner) | blue − | GND | Z42 → X42 jumper |
| W (bottom, outer) | red + | not used | – |

Rails in the Fritzing part run the full length. Many real full-size boards split each rail in the middle. Check with a meter. If yours is split, bridge rail Z and rail X across the split. Rail Y only needs its left half.

### Placement

| Part | Holes | Notes |
|---|---|---|
| Black Pill | G10–G29 and C10–C29 | USB-C to the right. G10 = 3V3 … G29 = B12. C10 = VB … C29 = 5V. |
| 10 kΩ, left PWM pull-down | J25–Z25 | A8 to GND. Stands over rail Y, which it does not touch. |
| 10 kΩ, right PWM pull-down | E32–E36 | B1 to GND. |

The Black Pill covers rows B–H of columns 9–30. Keep those holes empty. Each pin has holes I and J free above it and hole A below it.

Columns 32, 36, 38 and 40 are junctions off the Black Pill:

- 32 (rows A–E): B1 (R_PWM), with its pull-down.
- 36 (rows A–E): GND for that pull-down.
- 38: B12 (R_DIR). It enters at J38 and leaves at F38, under the A8 jumper on row I.
- 40: A8 (L_PWM).

### Jumpers on the board

| # | Net | From | To | Colour |
|---|---|---|---|---|
| 1 | GND | J11 | Z11 | black |
| 2 | 5V | J12 | Y12 | blue |
| 3 | GND | Z42 | X42 | black |
| 4 | L_PWM (A8) | I25 | I40 | orange |
| 5 | L_PWM (A8) | F40 | E40 | orange |
| 6 | R_DIR (B12) | J29 | J38 | purple |
| 7 | R_DIR (B12) | F38 | E38 | purple |
| 8 | R_PWM (B1) | A24 | C32 | orange |
| 9 | GND | A36 | X36 | black |

Jumper 8 runs along row A, then up between columns 31 and 32.

### Wires to the devices

| Device pin | Hole | Colour |
|---|---|---|
| VL53L0X VIN | J10 | red |
| VL53L0X GND | Z12 | black |
| VL53L0X SDA | J13 | grey |
| VL53L0X SCL | J14 | brown |
| IMU GND | Z6 | black |
| IMU VCC | I10 | red |
| IMU SDA | I13 | grey |
| IMU SCL | I14 | brown |
| IMU INT | J28 | pink |
| Left encoder B | J15 | white |
| Left encoder A | J16 | yellow |
| Left encoder GND | Z17 | green |
| Left encoder VCC | Y18 | blue |
| Right encoder B | J19 | white |
| Right encoder A | J20 | yellow |
| Right encoder GND | Z21 | green |
| Right encoder VCC | Y22 | blue |
| Left MD10C DIR | A23 | purple |
| Left MD10C GND | X27 | black |
| Left MD10C PWM | A40 | orange |
| Right MD10C PWM | A32 | orange |
| Right MD10C GND | X34 | black |
| Right MD10C DIR | A38 | purple |
| 12 V supply GND | X21 | black |

The IMU VCC, SDA and SCL wires leave holes in row I. They run along row I, then up between two columns, so they clear the wires in row J.

### One crossing

The IMU SDA wire crosses the VL53L0X VIN wire once, just above the top edge at column 10. It cannot be avoided here. Both I2C devices need 3V3, SDA and SCL. Those three pins only have two free holes each, I and J. The second SDA wire is boxed in between the 3V3 and SCL wires. The IMU sits above the other devices, so its INT wire crosses nothing.

### Build order

1. Plug in the Black Pill with USB-C to the right.
2. Fit jumpers 1–3 and check the rails with a meter: GND, 5V and 3V3 must not be shorted.
3. Fit jumpers 4–9 and the two 10 kΩ resistors.
4. Wire the devices.

### Notes

- No I2C pull-ups on the board. The VL53L0X and the GY-87 carry their own.
- 12 V and the motor leads do not touch the breadboard. Only the 12 V supply GND comes here.
- `gen_breadboard.py` asserts that each net joins exactly its own pins, that no two legs share a hole, that nothing sits under the Black Pill, that no wire passes over a used hole, and that the only crossing is the one above.

## Stripboard layout

Same signals as above, on stripboard for soldering. Component side shown. Devices sit around the board, each straight above or below its header.

![Stripboard view](stripboard.png)

Files:

- `stripboard.fzz`: Fritzing 0.9.6 sketch. Breadboard view only.
- `stripboard.svg` / `.png`: breadboard view exported by Fritzing.
- `gen_stripboard.py`: writes `stripboard.fzz`. It takes the signals from `PINS` in `wiring_common.py`. It asserts that every net joins exactly its own pins and that no wires or links cross. Rerun the commands in its header after a change.
- `weact-studio-black-pill.fzpz`: WeAct Black Pill part by vanepps, from https://forum.fritzing.org/t/stm32f303-stm32f103-robotdyn-blackpill/7623 (post 8). Its description says F401CE. The F401 and F411 boards share one PCB and one pin order. The generator asserts the pin order against the WeAct V3.1 board drawing: https://github.com/WeActStudio/WeActStudio.MiniSTM32F4x1/blob/master/Hardware/MiniF4x1Cx_V31%20Board%20Shape%20%E5%A4%96%E5%BD%A2.pdf

### Board

- 31 strips × 26 holes, about 80 × 67 mm.
- Strips run top to bottom. Strips are numbered 1–31 from the left. Holes along a strip are lettered A–Z from the top. `I21` is hole I on strip 21.
- The Black Pill sits across strips 6–25, USB-C to the right. Each pin has its own strip.
- All device headers sit in row C. Their wires leave over the top edge. Only the 12 V supply GND leaves over the bottom edge.
- Seen from the copper side, strip 1 is on the right.

### Cut list

25 cuts. Drill out the hole with a spot face cutter or a 3–4 mm drill.

| Hole | Why |
|---|---|
| N6 … N25 (20 cuts, every strip 6–25) | Splits the two Black Pill header rows. |
| J13, J14 | Free strips 13 and 14 (B5, B4) for the left encoder GND and VCC. |
| J17, J18 | Free strips 17 and 18 (A12, A11) for the right encoder GND and VCC. |
| H8 | Splits the 5V strip. Above H, strip 8 carries IMU INT. |

### Link list

14 insulated wire links on the component side. All run along one hole row. None cross.

| # | Net | From | To | Colour |
|---|---|---|---|---|
| 1 | 3V3 | I4 | I6 | red |
| 2 | 5V | I8 | I14 | blue |
| 3 | L_PWM (A8) | I21 | I29 | orange |
| 4 | GND | H5 | H7 | black |
| 5 | 5V | H14 | H18 | blue |
| 6 | GND | G7 | G13 | black |
| 7 | IMU INT (B13) | F8 | F24 | pink |
| 8 | GND | E13 | E17 | black |
| 9 | SDA (B9) | E2 | E9 | grey |
| 10 | SCL (B8) | D3 | D10 | brown |
| 11 | GND | S27 | S30 | black |
| 12 | GND | T24 | T27 | black |
| 13 | R_PWM (B1) | U20 | U26 | orange |
| 14 | L_DIR (B0) | V19 | V28 | purple |

### Part placement

Headers are male pin headers. Pins are listed left to right.

| Part | Holes | Pins |
|---|---|---|
| Black Pill, in 2×20 female sockets | K6–K25 and Q6–Q25 | K6 = 3V3 … K25 = B12. Q6 = VB … Q25 = 5V. |
| VL53L0X header, 1×4 | C2–C5 | SDA, SCL, VIN, GND |
| GY-87 header, 1×5 | C6–C10 | VCC_IN, GND, INTA, SDA, SCL |
| Left encoder header, 1×4 | C11–C14 | B, A, GND, VCC (5V) |
| Right encoder header, 1×4 | C15–C18 | B, A, GND, VCC (5V) |
| Right MD10C header, 1×3 | C25–C27 | DIR, PWM, GND |
| Left MD10C header, 1×3 | C28–C30 | DIR, PWM, GND |
| 12 V supply GND header, 1×1 | Y30 | GND |
| 10 kΩ, left PWM pull-down | H21–H27 | A8 to GND |
| 10 kΩ, right PWM pull-down | S20–S24 | B1 to GND |

Power strips:

- GND: strips 27 and 30 (full length), strip 7 above the Black Pill, strip 24 below it, strips 13 and 17 above J, strip 5 (full length).
- 5V: strip 8 from H down to the Black Pill, strips 14 and 18 above J.
- 3V3: strip 6 above the Black Pill, strip 4 (full length).

Wire colours follow the tables above.

### Build order

1. Make the 25 cuts on the copper side. Mind the mirror: strip 1 is on the right.
2. Check each cut with a meter. K and Q of the same strip must be open.
3. Solder the 14 links.
4. Solder the two 10 kΩ resistors.
5. Solder the 2×20 female sockets for the Black Pill.
6. Solder the pin headers.
7. With nothing plugged in, check that GND, 5V and 3V3 are not shorted to each other.
8. Plug in the Black Pill with USB-C to the right. Plug in the devices.

### Notes

- No I2C pull-ups on the board. The VL53L0X and the GY-87 carry their own.
- 12 V and the motor leads do not touch this board. They go straight to the MD10C terminals. Only the 12 V supply GND comes here.
- The GND strips above and below the Black Pill meet through the Black Pill's own GND pins. Unplug the Black Pill and they are separate.
- Rows J and R sit under the Black Pill edge. Keep them free, apart from the J cuts. Rows L–P sit under the board.
- Solder the Black Pill SWD header pointing up, not into the stripboard.
- The headers, resistors and devices in the sketch are labelled stand-ins drawn on the hole grid.
