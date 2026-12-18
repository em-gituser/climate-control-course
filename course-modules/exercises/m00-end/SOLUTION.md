# Solution: bring up the plant link

Three faults, each enough on its own to stop the node controlling the house. Work from the outside
in: does anything leave the chip, does anything arrive, is it used?

## Fault 1: the wrong UART

**Symptom:** `lockstep lost at step 1: received []`. `link.log` is empty, and `console.log` has a line
starting `$A,1` among the reports.

**Cause:** the devicetree overlay points `plant-link` at `usart2`, which is the console.

**Fix:** in `app/boards/stm32f4_disco.overlay`, `plant-link = &usart3;`

## Fault 2: the line never ends

**Symptom:** commands reach the model, and the node reports `mode=safe` for ever.

**Cause:** the receive interrupt only ends a line on `\n`. Renode ends the text it types with `\r`,
so no line is ever queued.

**Fix:** accept either ending, and ignore the empty line between the two of a CR LF pair:

```cpp
if (byte == '\n' || byte == '\r') {
    if (!overflow && length > 0) {
```

## Fault 3: waiting for a reply that cannot exist

**Symptom:** the same: `mode=safe` for ever.

**Cause:** `fresh_reading(step)` asks for the reply to this step's command. That command has not been
sent yet. The newest reply that can exist answers the previous step.

**Fix:** `fresh_reading(step - 1)`.

## Reporting the readings

`readings` is a `std::optional`, so print the extra fields only when it holds a value:

```cpp
printk("climate-node: step=%u mode=%s heat=%d fan=%d cool=%d", ...);
if (readings) {
    printk(" temp_mc=%d rh_permille=%d co2_ppm=%d nh3_ppb=%d", readings->temp_mc,
           readings->rh_permille, readings->co2_ppm, readings->nh3_ppb);
}
printk("\n");
```

The values are integers in small units, so `printk` needs no floating point support.

## Common mistakes

| Mistake | What you see |
| --- | --- |
| Accepting a reading from any step | Works here, but a delayed reply would be used as if it were current |
| Removing the missed reading count | The fail safe criterion fails |
| Printing before testing `readings` | Undefined behaviour at step 1, when the optional is empty |

## Expected result

4/4. `console.log` shows the readings moving:

```
climate-node: step=2 mode=auto heat=50 fan=100 cool=0 temp_mc=20007 rh_permille=599 co2_ppm=1503 nh3_ppb=10032
climate-node: step=60 mode=auto heat=781 fan=150 cool=0 temp_mc=20875 rh_permille=568 co2_ppm=1699 nh3_ppb=11034
climate-node: step=300 mode=auto heat=382 fan=150 cool=0 temp_mc=22470 rh_permille=508 co2_ppm=2181 nh3_ppb=14048
```

Over the first five simulated minutes the temperature climbs from 20 C to about 22.5 C, humidity
falls from 60 % to 51 %, and CO2 and NH3 rise towards their limits. Why they behave like that is the
subject of the second Module 0 lesson.
