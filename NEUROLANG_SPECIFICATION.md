# NeuroLang Specification (Version 2.0)

**NeuroLang** is a custom educational programming language designed for **NeuroCompiler 2.0**. It combines Python's clean indentation-based block syntax with intuitive Roman Urdu keywords.

---

## 1. Syntax Fundamentals

### 1.1 Source Encoding & Comments
- NeuroLang programs are encoded in UTF-8 text files with the `.nl` file extension.
- Single-line comments start with `#` and extend to the end of the line:
  ```neurolang
  # Yeh aik comment hai
  rakho x = 10  # inline comment
  ```

### 1.2 Statements and Blocks
- Statements terminate at line endings (`NEWLINE`). Semicolons are not required and not used in idiomatic NeuroLang.
- Code blocks are introduced by a colon (`:`) followed by an indented block indented by 4 spaces.
- Indentation blocks end with a dedentation (`DEDENT`).

---

## 2. Keywords (22 Official Roman Urdu Keywords)

| Keyword | Urdu Origin | Meaning / English Equivalent | Example |
|---------|-------------|------------------------------|---------|
| `rakho` | رکھو | Declare variable | `rakho x = 10` |
| `dikhao` | دکھاؤ | Print to standard output | `dikhao("Salam")` |
| `lo` | لو | Read standard input | `rakho naam = lo("Naam: ")` |
| `agar` | اگر | If conditional | `agar x > 5:` |
| `warna` | ورنہ | Else conditional | `warna:` |
| `warna_agar` | ورنہ اگر | Else if conditional | `warna_agar x == 5:` |
| `jabtak` | جب تک | While loop | `jabtak i < 10:` |
| `har` | ہر | For loop iterator | `har item mein fehrist:` |
| `mein` | میں | In operator (for iteration) | `har x mein nums:` |
| `kaam` | کام | Function definition | `kaam square(n: adad):` |
| `wapas` | واپس | Return from function | `wapas n * n` |
| `sach` | سچ | Boolean literal True | `rakho chal_raha_hai = sach` |
| `jhoot` | جھوٹ | Boolean literal False | `rakho khatam = jhoot` |
| `aur` | اور | Logical AND | `agar a aur b:` |
| `ya` | یا | Logical OR | `agar a ya b:` |
| `nahi` | نہیں | Logical NOT | `agar nahi flag:` |
| `shamil` | شامل | Module import | `shamil "geometry"` |
| `roko` | روکو | Break loop execution | `roko` |
| `agla` | اگلا | Continue to next loop iteration | `agla` |
| `guzro` | گزرو | Pass / no-operation statement | `guzro` |
| `khaali` | خالی | Null / None value | `rakho ptr = khaali` |

---

## 3. Data Types

NeuroLang features strong typing with optional static type annotations and automatic type inference:

| Data Type | Description | Literals / Examples |
|-----------|-------------|---------------------|
| `adad` | 64-bit Signed Integer | `0`, `42`, `-100` |
| `ashariya` | Double-precision Floating Point | `3.14`, `0.0`, `-2.5` |
| `matn` | UTF-8 String | `"Salam"`, `'NeuroLang'` |
| `bool` | Boolean | `sach` (true), `jhoot` (false) |
| `fehrist` | Dynamic homogeneous/heterogeneous list | `[1, 2, 3]`, `["A", "B"]` |
| `khaali` | Null / None type | `khaali` |

### Variable Declarations
```neurolang
# Type Inferred:
rakho count = 10
rakho price = 99.50
rakho title = "Compiler"

# Explicitly Typed:
rakho count: adad = 10
rakho price: ashariya = 99.50
rakho title: matn = "Compiler"
rakho items: fehrist = [1, 2, 3]
```

---

## 4. Expressions & Operators

### Precedence Hierarchy (Highest to Lowest):
1. **Primary**: Literals, Identifiers, Calls `func()`, Indexing `arr[i]`, Grouping `(expr)`
2. **Unary**: `-`, `+`, `nahi`
3. **Multiplicative**: `*`, `/`, `%`
4. **Additive**: `+`, `-`
5. **Relational**: `<`, `<=`, `>`, `>=`
6. **Equality**: `==`, `!=`
7. **Logical AND**: `aur`
8. **Logical OR**: `ya`
9. **Assignment**: `=`

---

## 5. Control Flow

### If-Else Statements:
```neurolang
agar score >= 90:
    dikhao("A Grade")
warna_agar score >= 75:
    dikhao("B Grade")
warna:
    dikhao("Pass")
```

### While Loops:
```neurolang
rakho i = 0
jabtak i < 5:
    dikhao(i)
    i = i + 1
```

### For Loops:
```neurolang
rakho numbers = [10, 20, 30]
har n mein numbers:
    dikhao(n)
```

---

## 6. Functions

Functions are first-class constructs declared using `kaam`:
```neurolang
kaam factorial(n: adad) -> adad:
    agar n <= 1:
        wapas 1
    wapas n * factorial(n - 1)

dikhao(factorial(5))
```

---

## 7. Multi-File Module System

Modules can be imported using `shamil`:
```neurolang
# geometry.nl
kaam area(w: adad, h: adad) -> adad:
    wapas w * h

# main.nl
shamil "geometry"
rakho total = area(10, 20)
dikhao(total)
```
- Modules are resolved from `<name>.nl` or `modules/<name>.nl`.
- Circular imports are strictly detected and prevented with diagnostic code `S3014`.
