# Diff drive wiring

WeAct Black Pill STM32F411CE on a breadboard, two Cytron MD10C drivers, two Pololu #4755 gearmotors, a VL53L0X and a placeholder IMU.

![Breadboard view](wiring_breadboard.png)

Files:

- `wiring.fzz`: Fritzing 0.9.6 sketch. Breadboard view only. Schematic and PCB views show ratsnest lines.
- `wiring_breadboard.svg` / `.png`: breadboard view exported by Fritzing.
- `gen_wiring.py`: writes `wiring.fzz`. To move a signal, edit `PINS` and rerun the commands in its header.

The Fritzing sketch uses the core Blue Pill (STM32F103C8T6) part as a stand-in for the Black Pill. The side with B12…3V3 matches the Black Pill. The other side does not match pin for pin. Wire by the silkscreen labels, not by position. All other boxes are labelled stand-ins.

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

## Left motor (old single motor)

| Black Pill | Device pin | Wire | Notes |
|---|---|---|---|
| PA8 | Left MD10C PWM | orange | TIM1_CH1, 20 kHz |
| PB0 | Left MD10C DIR | purple | GPIO |
| GND | Left MD10C GND | black | MD10C logic ground |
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
| PB1 | Right MD10C PWM | orange | TIM3_CH4, 20 kHz |
| PB12 | Right MD10C DIR | purple | GPIO |
| GND | Right MD10C GND | black | MD10C logic ground |
| PB1 | 10 kΩ to GND | – | Pull-down, keeps the motor off during reset |
| PA15 | Right encoder A | yellow | TIM2_CH1 |
| PB3 | Right encoder B | white | TIM2_CH2 |
| 5V | Right encoder Vcc | blue | |
| GND | Right encoder GND | green | |
| – | Right MD10C MA → motor M1 | red | Motor power lead |
| – | Right MD10C MB → motor M2 | black | Motor power lead |

The right motor is mirrored. Wire it the same way as the left one. Firmware Kconfig options invert its encoder and direction.

The encoder colours are the Pololu cable colours. Motor leads: red and black.

## VL53L0X (I2C1, address 0x29)

| Black Pill | Device pin | Wire | Notes |
|---|---|---|---|
| 3V3 | VIN | red | |
| GND | GND | black | |
| PB8 | SCL | brown | I2C1 SCL |
| PB9 | SDA | grey | I2C1 SDA |
| – | GPIO1, XSHUT | – | Not connected |

## IMU – TBD

Chip not chosen yet. It shares I2C1 with the VL53L0X.

| Black Pill | Device pin | Wire | Notes |
|---|---|---|---|
| 3V3 | VCC | red | |
| GND | GND | black | |
| PB8 | SCL | brown | Shared with VL53L0X |
| PB9 | SDA | grey | Shared with VL53L0X |
| PB13 | INT | pink | Optional, unused for now |

Most breakouts carry their own I2C pull-ups. Check that the combined pull-up is not below about 2 kΩ.

## Notes

- The encoder needs at least 3.5 V, so it runs from the 5V pin (USB VBUS). 3V3 is too low. It powers up and down with the MCU.
- Encoder outputs swing to 5 V. PB6, PB7, PA15 and PB3 are 5 V tolerant (FT). FT pins only tolerate 5 V while the MCU is powered.
- PA15 and PB3 are JTAG pins. They are free because debug is SWD only.
- The MD10C needs at least 3 V for logic high. The F411 drives about 2.9 V or more at 8 mA, and the MD10C input draws far less. A 74AHCT125 buffer is the fallback.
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
 [ IMU TBD ]  VCC=3V3  GND  SCL=PB8  SDA=PB9  INT=PB13 (optional)
```

## Stripboard layout

Same signals as above, on stripboard for soldering. Component side shown. Devices sit around the board, each straight above or below its header.

![Stripboard view](stripboard.png)

Files:

- `stripboard.fzz`: Fritzing 0.9.6 sketch. Breadboard view only.
- `stripboard.svg` / `.png`: breadboard view exported by Fritzing.
- `gen_stripboard.py`: writes `stripboard.fzz`. It takes the signals from `PINS` in `gen_wiring.py`. It asserts that every net joins exactly its own pins and that no wires or links cross. Rerun the commands in its header after a change.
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
| IMU – TBD header, 1×5 | C6–C10 | VCC, GND, INT, SDA, SCL |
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

- No I2C pull-ups on the board. The VL53L0X and most IMU breakouts carry their own.
- 12 V and the motor leads do not touch this board. They go straight to the MD10C terminals. Only the 12 V supply GND comes here.
- The GND strips above and below the Black Pill meet through the Black Pill's own GND pins. Unplug the Black Pill and they are separate.
- Rows J and R sit under the Black Pill edge. Keep them free, apart from the J cuts. Rows L–P sit under the board.
- Solder the Black Pill SWD header pointing up, not into the stripboard.
- The headers, resistors and devices in the sketch are labelled stand-ins drawn on the hole grid.
