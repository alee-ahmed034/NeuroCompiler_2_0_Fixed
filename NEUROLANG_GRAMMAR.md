# NeuroLang 2.0 Formal Grammar (EBNF)

Formal Extended Backus-Naur Form (EBNF) specification for **NeuroLang 2.0**.

---

```ebnf
(* Program Structure *)
program         = { statement | NEWLINE } , EOF ;

(* Statements *)
statement       = var_decl
                | func_decl
                | import_stmt
                | if_stmt
                | while_stmt
                | for_stmt
                | return_stmt
                | print_stmt
                | break_stmt
                | continue_stmt
                | pass_stmt
                | expr_stmt ;

(* Variable Declaration *)
var_decl        = "rakho" , IDENTIFIER , [ ":" , type_spec ] , [ "=" , expression ] , NEWLINE ;

(* Function Declaration *)
func_decl       = "kaam" , IDENTIFIER , "(" , [ param_list ] , ")" , [ "->" , type_spec ] , ":" , block ;

param_list      = parameter , { "," , parameter } ;
parameter       = IDENTIFIER , [ ":" , type_spec ] ;

type_spec       = "adad" | "ashariya" | "matn" | "bool" | "fehrist" | "khaali" ;

(* Block Structure *)
block           = NEWLINE , INDENT , { statement } , DEDENT ;

(* Import Statement *)
import_stmt     = "shamil" , ( IDENTIFIER | STRING_LITERAL ) , NEWLINE ;

(* Control Flow Statements *)
if_stmt         = "agar" , expression , ":" , block
                  , { "warna_agar" , expression , ":" , block }
                  , [ "warna" , ":" , block ] ;

while_stmt      = "jabtak" , expression , ":" , block ;

for_stmt        = "har" , IDENTIFIER , "mein" , expression , ":" , block ;

return_stmt     = "wapas" , [ expression ] , NEWLINE ;

print_stmt      = "dikhao" , "(" , [ arg_list ] , ")" , NEWLINE ;

break_stmt      = "roko" , NEWLINE ;
continue_stmt   = "agla" , NEWLINE ;
pass_stmt       = "guzro" , NEWLINE ;

expr_stmt       = expression , NEWLINE ;

(* Expressions *)
expression      = assignment ;

assignment      = ( IDENTIFIER | index_expr ) , "=" , assignment
                | logical_or ;

logical_or      = logical_and , { "ya" , logical_and } ;

logical_and     = equality , { "aur" , equality } ;

equality        = relational , { ( "==" | "!=" ) , relational } ;

relational      = addition , { ( "<" | "<=" | ">" | ">=" ) , addition } ;

addition        = multiplication , { ( "+" | "-" ) , multiplication } ;

multiplication  = unary , { ( "*" | "/" | "%" ) , unary } ;

unary           = ( "-" | "+" | "nahi" ) , unary
                | call_index ;

call_index      = primary , { "(" , [ arg_list ] , ")" | "[" , expression , "]" | "." , IDENTIFIER } ;

primary         = INTEGER_LITERAL
                | FLOAT_LITERAL
                | STRING_LITERAL
                | "sach"
                | "jhoot"
                | "khaali"
                | IDENTIFIER
                | list_literal
                | input_expr
                | "(" , expression , ")" ;

list_literal    = "[" , [ arg_list ] , "]" ;

input_expr      = "lo" , "(" , [ expression ] , ")" ;

arg_list        = expression , { "," , expression } ;

(* Lexical Terminals *)
IDENTIFIER      = ( LETTER | "_" ) , { LETTER | DIGIT | "_" } ;
INTEGER_LITERAL = DIGIT , { DIGIT } ;
FLOAT_LITERAL   = DIGIT , { DIGIT } , "." , DIGIT , { DIGIT } ;
STRING_LITERAL  = '"' , { ANY_CHAR_EXCEPT_QUOTE } , '"' ;
LETTER          = "a" ... "z" | "A" ... "Z" ;
DIGIT           = "0" ... "9" ;
```
