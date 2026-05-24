# Sentinel-X Hardware Reference

## Chassis and Frame
The Sentinel-X chassis is a compact upright unit roughly the size of an office filing
cabinet, built on a welded aluminum frame with impact-resistant polymer panels. A
vertical sensor mast holds scanning hardware at several shelf heights. The narrow
footprint lets the robot work in standard 1.5-meter warehouse aisles without any facility
modification.

## Sensor Suite
Sentinel-X carries a 360-degree lidar unit, four depth cameras, and a dedicated barcode
and RFID scanning array on the mast. Ultrasonic sensors at the base detect low obstacles
and confirm dock alignment. Together the sensors support both navigation and inventory
scanning without requiring separate hardware passes.

## Compute and Connectivity
Onboard compute is an ARM-based module with a dedicated neural accelerator for vision
processing. The robot connects over dual-band Wi-Fi 6 and falls back to a cellular modem
where Wi-Fi coverage is weak. Scan data is buffered locally and synced when a connection
is available, so brief network gaps do not interrupt operation.

## Drive System and Motion
Sentinel-X uses a two-wheel differential drive with a top speed of 1.5 meters per second,
deliberately limited for safe operation alongside warehouse staff. Caster wheels provide
stability. The robot can clear floor transitions up to 12 millimeters and operates on
standard concrete and sealed warehouse flooring.

## Environmental Ratings
Sentinel-X is rated for indoor operation between 0 and 40 degrees Celsius and up to 85
percent non-condensing humidity. It carries an IP54 rating against dust and incidental
splashes. It is not rated for outdoor use, freezer environments, or wash-down areas.
