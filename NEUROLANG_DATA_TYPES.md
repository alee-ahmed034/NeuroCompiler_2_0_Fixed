# NeuroLang 2.0 – Data Types & Type System

NeuroLang features strong typing designed to balance simplicity with safety. It supports both automatic static type inference and explicit type annotations.

---

## The Type Catalog

### 1. `adad` (عدد – Integer)
- **Description:** 64-bit signed integer numbers.
- **Literals:** `0`, `1`, `42`, `-100`, `999999`
- **Supported Operations:**
  - Addition: `+`
  - Subtraction: `-`
  - Multiplication: `*`
  - Integer Division: `/`
  - Modulo: `%`
  - Relational: `<`, `<=`, `>`, `>=`, `==`, `!=`
- **Example:**
  ```neurolang
  rakho count: adad = 100
  rakho remainder = count % 7
  ```

### 2. `ashariya` (اعشاریہ – Float)
- **Description:** Double-precision floating-point real numbers.
- **Literals:** `0.0`, `3.14159`, `-2.718`, `10.5`
- **Supported Operations:** Arithmetic (`+`, `-`, `*`, `/`) and comparisons.
- **Example:**
  ```neurolang
  rakho rate: ashariya = 12.5
  rakho interest = rate * 2.0
  ```

### 3. `matn` (متن – String)
- **Description:** UTF-8 encoded text sequences.
- **Literals:** `"Salam"`, `'NeuroLang'`, `""`
- **Supported Operations:**
  - Concatenation: `+` (e.g. `"Neuro" + "Lang"`)
  - Indexing: `s[0]` returns the first character
  - Length: `lambai(s)`
  - Comparisons: `==`, `!=`
- **Example:**
  ```neurolang
  rakho pehla = "Salam"
  rakho dunya = "Dunya"
  dikhao(pehla + " " + dunya)
  ```

### 4. `bool` (بولیئن – Boolean)
- **Description:** Logical truth values.
- **Literals:** `sach` (True), `jhoot` (False)
- **Supported Operations:**
  - Logical AND: `aur`
  - Logical OR: `ya`
  - Logical NOT: `nahi`
  - Equality: `==`, `!=`
- **Example:**
  ```neurolang
  rakho active: bool = sach
  rakho finished = nahi active
  ```

### 5. `fehrist` (فہرست – List)
- **Description:** Dynamically-sized indexed collections.
- **Literals:** `[]`, `[1, 2, 3]`, `["A", "B", "C"]`
- **Supported Operations:**
  - Index access: `arr[0]`
  - Index update: `arr[1] = 99`
  - Append item: `arr.shamil(item)` or `jodo(arr, item)`
  - Remove last: `arr.pop()`
  - Sequence length: `lambai(arr)`
  - Iteration: `har item mein arr:`
- **Example:**
  ```neurolang
  rakho marks: fehrist = [85, 92, 78]
  marks.shamil(95)
  dikhao("Kul adad:", lambai(marks))
  ```

### 6. `khaali` (خالی – Null)
- **Description:** Represents empty state or absent reference.
- **Literals:** `khaali`
- **Supported Operations:** `==`, `!=`
- **Example:**
  ```neurolang
  rakho ptr = khaali
  agar ptr == khaali:
      dikhao("Reference khaali hai")
  ```

---

## Type Conversions Builtins

| Function | Argument Type | Returns | Description |
|----------|---------------|---------|-------------|
| `adad_banao(x)` | `matn` or `ashariya` | `adad` | Converts string or float to integer |
| `ashariya_banao(x)` | `matn` or `adad` | `ashariya` | Converts string or integer to float |
| `matn_banao(x)` | any | `matn` | Converts value to string representation |
| `qisam(x)` | any | `matn` | Returns type name ("adad", "matn", etc.) |
