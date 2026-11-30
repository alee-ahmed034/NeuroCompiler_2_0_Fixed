# NeuroLang 2.0 – Keyword Reference Guide

This document details all 22 official Roman Urdu keywords recognized by the NeuroLang compiler and IDE.

---

## Complete Keyword Catalog

### 1. `rakho` (رکھو)
- **English Equivalent:** `let` / `var`
- **Purpose:** Declares a new variable in the current scope with optional type and initializer.
- **Syntax:** `rakho <name>[: <type>] = <value>`
- **Example:**
  ```neurolang
  rakho total = 100
  rakho message: matn = "Khush Amdeed"
  ```

### 2. `dikhao` (دکھاؤ)
- **English Equivalent:** `print` / `console.log`
- **Purpose:** Emits one or more values formatted as text to standard console output.
- **Syntax:** `dikhao(<expr1>[, <expr2>, ...])`
- **Example:**
  ```neurolang
  dikhao("Nateeja:", 42)
  ```

### 3. `lo` (لو)
- **English Equivalent:** `input`
- **Purpose:** Prompts the user and reads text input from standard input.
- **Syntax:** `lo([prompt_string])`
- **Example:**
  ```neurolang
  rakho naam = lo("Apna naam darj karein: ")
  ```

### 4. `agar` (اگر)
- **English Equivalent:** `if`
- **Purpose:** Begins a conditional execution block executed when condition evaluates to `sach`.
- **Syntax:** `agar <condition>:`
- **Example:**
  ```neurolang
  agar x > 0:
      dikhao("Musbat adad")
  ```

### 5. `warna_agar` (ورنہ اگر)
- **English Equivalent:** `elif` / `else if`
- **Purpose:** Chained alternative condition when preceding `agar` or `warna_agar` was `jhoot`.
- **Syntax:** `warna_agar <condition>:`
- **Example:**
  ```neurolang
  warna_agar x == 0:
      dikhao("Sifar")
  ```

### 6. `warna` (ورنہ)
- **English Equivalent:** `else`
- **Purpose:** Fallback block executed when all preceding conditions are `jhoot`.
- **Syntax:** `warna:`
- **Example:**
  ```neurolang
  warna:
      dikhao("Manfi adad")
  ```

### 7. `jabtak` (جب تک)
- **English Equivalent:** `while`
- **Purpose:** Repeats an indented block as long as the loop condition remains `sach`.
- **Syntax:** `jabtak <condition>:`
- **Example:**
  ```neurolang
  rakho i = 0
  jabtak i < 5:
      dikhao(i)
      i = i + 1
  ```

### 8. `har` (ہر)
- **English Equivalent:** `for`
- **Purpose:** Iterates over elements in a sequence (`fehrist` list or `matn` string).
- **Syntax:** `har <var> mein <iterable>:`
- **Example:**
  ```neurolang
  har num mein [10, 20, 30]:
      dikhao(num)
  ```

### 9. `mein` (میں)
- **English Equivalent:** `in`
- **Purpose:** Separator keyword in `har ... mein ...:` loops.

### 10. `kaam` (کام)
- **English Equivalent:** `def` / `function`
- **Purpose:** Declares a named, reusable function with typed parameters and return type.
- **Syntax:** `kaam <name>(<params>) [-> <return_type>]:`
- **Example:**
  ```neurolang
  kaam jor(a: adad, b: adad) -> adad:
      wapas a + b
  ```

### 11. `wapas` (واپس)
- **English Equivalent:** `return`
- **Purpose:** Immediately exits the current function and optionally passes a value to the caller.
- **Syntax:** `wapas [<expression>]`
- **Example:**
  ```neurolang
  wapas a * b
  ```

### 12. `sach` (سچ)
- **English Equivalent:** `True`
- **Purpose:** Boolean literal representing true condition.

### 13. `jhoot` (جھوٹ)
- **English Equivalent:** `False`
- **Purpose:** Boolean literal representing false condition.

### 14. `aur` (اور)
- **English Equivalent:** `and` / `&&`
- **Purpose:** Logical conjunction operator.
- **Example:**
  ```neurolang
  agar a > 0 aur b > 0:
      dikhao("Dono musbat hain")
  ```

### 15. `ya` (یا)
- **English Equivalent:** `or` / `||`
- **Purpose:** Logical disjunction operator.
- **Example:**
  ```neurolang
  agar a == 0 ya b == 0:
      dikhao("Aik sifar hai")
  ```

### 16. `nahi` (نہیں)
- **English Equivalent:** `not` / `!`
- **Purpose:** Logical unary inversion operator.
- **Example:**
  ```neurolang
  agar nahi khali:
      dikhao("Bhara hua hai")
  ```

### 17. `shamil` (شامل)
- **English Equivalent:** `import`
- **Purpose:** Imports symbols from another project module file (`.nl`).
- **Syntax:** `shamil "<module_name>"` or `shamil <module_name>`
- **Example:**
  ```neurolang
  shamil "mathematics"
  ```

### 18. `roko` (روکو)
- **English Equivalent:** `break`
- **Purpose:** Immediately terminates the enclosing `jabtak` or `har` loop.
- **Example:**
  ```neurolang
  agar item == talaash:
      roko
  ```

### 19. `agla` (اگلا)
- **English Equivalent:** `continue`
- **Purpose:** Skips the rest of the current iteration and jumps to the next cycle.
- **Example:**
  ```neurolang
  agar num % 2 == 1:
      agla
  ```

### 20. `guzro` (گزرو)
- **English Equivalent:** `pass`
- **Purpose:** No-op statement used when syntactically an indented block is required.
- **Example:**
  ```neurolang
  agar tayyar_hai:
      guzro
  ```

### 21. `khaali` (خالی)
- **English Equivalent:** `None` / `null`
- **Purpose:** Represents the absence of a value.
- **Example:**
  ```neurolang
  rakho result = khaali
  ```
