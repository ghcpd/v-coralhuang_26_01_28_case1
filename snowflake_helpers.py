from __future__ import annotations

import typing as t

from sqlglot import exp, generator, parser, tokens, transforms

# Compatibility shims for newer sqlglot versions
if not hasattr(exp, "ArrayJoin") and hasattr(exp, "ArrayToString"):
    exp.ArrayJoin = exp.ArrayToString

__all__ = [
    "exp",
    "generator",
    "parser",
    "tokens",
    "transforms",
    "Dialect",
    "date_trunc_to_time",
    "datestrtodate_sql",
    "inline_array_sql",
    "max_or_greatest",
    "min_or_least",
    "rename_func",
    "timestamptrunc_sql",
    "timestrtotime_sql",
    "var_map_sql",
    "seq_get",
    "binary_range_parser",
    "TokenType",
    "_parse_to_timestamp",
    "_parse_object_construct",
    "_parse_datediff",
    "_unix_to_time_sql",
    "_parse_date_part",
    "_div0_to_if",
    "_zeroifnull_to_if",
    "_nullifzero_to_if",
    "_datatype_sql",
    "_regexpilike_sql",
    "_parse_convert_timezone",
    "_parse_regexp_replace",
    "_show_parser",
    "ts_or_ds_to_date_sql",
    "format_time_lambda",
    "snowflake_unnest_select",
]
from sqlglot.dialects.dialect import (
    Dialect,
    date_trunc_to_time,
    datestrtodate_sql,
    inline_array_sql,
    max_or_greatest,
    min_or_least,
    rename_func,
    timestamptrunc_sql,
    timestrtotime_sql,
    var_map_sql,
)

try:
    from sqlglot.dialects.dialect import format_time_lambda
except ImportError:
    def format_time_lambda(expression_type, *args, **kwargs):
        # Fallback for sqlglot versions without format_time_lambda
        return lambda _args: expression_type.from_arg_list(_args)

try:
    from sqlglot.dialects.dialect import ts_or_ds_to_date_sql
except ImportError:
    def ts_or_ds_to_date_sql(*args, **kwargs):
        # Fallback: no-op converter
        return lambda self, e: self.sql(e, "this")
from sqlglot.expressions import Literal
from sqlglot.helper import seq_get
from sqlglot.parser import binary_range_parser
from sqlglot.tokens import TokenType


def _check_int(s: str) -> bool:
    if s[0] in ("-", "+"):
        return s[1:].isdigit()
    return s.isdigit()


# from https://docs.snowflake.com/en/sql-reference/functions/to_timestamp.html
def _parse_to_timestamp(args: t.List) -> t.Union[exp.StrToTime, exp.UnixToTime]:
    if len(args) == 2:
        first_arg, second_arg = args
        if second_arg.is_string:
            # case: <string_expr> [ , <format> ]
            return format_time_lambda(exp.StrToTime, "snowflake")(args)

        # case: <numeric_expr> [ , <scale> ]
        if second_arg.name not in ["0", "3", "9"]:
            raise ValueError(
                f"Scale for snowflake numeric timestamp is {second_arg}, but should be 0, 3, or 9"
            )

        if second_arg.name == "0":
            timescale = exp.UnixToTime.SECONDS
        elif second_arg.name == "3":
            timescale = exp.UnixToTime.MILLIS
        elif second_arg.name == "9":
            timescale = exp.UnixToTime.MICROS

        return exp.UnixToTime(this=first_arg, scale=timescale)

    from sqlglot.optimizer.simplify import simplify_literals

    # The first argument might be an expression like 40 * 365 * 86400, so we try to
    # reduce it using `simplify_literals` first and then check if it's a Literal.
    first_arg = seq_get(args, 0)
    if not isinstance(simplify_literals(first_arg, root=True), Literal):
        # case: <variant_expr>
        return format_time_lambda(exp.StrToTime, "snowflake", default=True)(args)

    if first_arg.is_string:
        if _check_int(first_arg.this):
            # case: <integer>
            return exp.UnixToTime.from_arg_list(args)

        # case: <date_expr>
        return format_time_lambda(exp.StrToTime, "snowflake", default=True)(args)

    # case: <numeric_expr>
    return exp.UnixToTime.from_arg_list(args)


def _parse_object_construct(args: t.List) -> t.Union[exp.StarMap, exp.Struct]:
    expression = parser.parse_var_map(args)

    if isinstance(expression, exp.StarMap):
        return expression

    return exp.Struct(
        expressions=[
            t.cast(exp.Condition, k).eq(v) for k, v in zip(expression.keys, expression.values)
        ]
    )


def _parse_datediff(args: t.List) -> exp.DateDiff:
    return exp.DateDiff(this=seq_get(args, 2), expression=seq_get(args, 1), unit=seq_get(args, 0))


def _unix_to_time_sql(self: Snowflake.Generator, expression: exp.UnixToTime) -> str:
    scale = expression.args.get("scale")
    timestamp = self.sql(expression, "this")
    if scale in [None, exp.UnixToTime.SECONDS]:
        return f"TO_TIMESTAMP({timestamp})"
    if scale == exp.UnixToTime.MILLIS:
        return f"TO_TIMESTAMP({timestamp}, 3)"
    if scale == exp.UnixToTime.MICROS:
        return f"TO_TIMESTAMP({timestamp}, 9)"

    raise ValueError("Improper scale for timestamp")


# https://docs.snowflake.com/en/sql-reference/functions/date_part.html
# https://docs.snowflake.com/en/sql-reference/functions-date-time.html#label-supported-date-time-parts
def _parse_date_part(self: Snowflake.Parser) -> t.Optional[exp.Expression]:
    this = self._parse_var() or self._parse_type()

    if not this:
        return None

    self._match(TokenType.COMMA)
    expression = self._parse_bitwise()

    name = this.name.upper()
    if name.startswith("EPOCH"):
        if name.startswith("EPOCH_MILLISECOND"):
            scale = 10**3
        elif name.startswith("EPOCH_MICROSECOND"):
            scale = 10**6
        elif name.startswith("EPOCH_NANOSECOND"):
            scale = 10**9
        else:
            scale = None

        ts = self.expression(exp.Cast, this=expression, to=exp.DataType.build("TIMESTAMP"))
        to_unix: exp.Expression = self.expression(exp.TimeToUnix, this=ts)

        if scale:
            to_unix = exp.Mul(this=to_unix, expression=exp.Literal.number(scale))

        return to_unix

    return self.expression(exp.Extract, this=this, expression=expression)


# https://docs.snowflake.com/en/sql-reference/functions/div0
def _div0_to_if(args: t.List) -> exp.If:
    cond = exp.EQ(this=seq_get(args, 1), expression=exp.Literal.number(0))
    true = exp.Literal.number(0)
    false = exp.Div(this=seq_get(args, 0), expression=seq_get(args, 1))
    return exp.If(this=cond, true=true, false=false)


# https://docs.snowflake.com/en/sql-reference/functions/zeroifnull
def _zeroifnull_to_if(args: t.List) -> exp.If:
    cond = exp.Is(this=seq_get(args, 0), expression=exp.Null())
    return exp.If(this=cond, true=exp.Literal.number(0), false=seq_get(args, 0))


# https://docs.snowflake.com/en/sql-reference/functions/zeroifnull
def _nullifzero_to_if(args: t.List) -> exp.If:
    cond = exp.EQ(this=seq_get(args, 0), expression=exp.Literal.number(0))
    return exp.If(this=cond, true=exp.Null(), false=seq_get(args, 0))


def _datatype_sql(self: Snowflake.Generator, expression: exp.DataType) -> str:
    if expression.is_type("array"):
        return "ARRAY"
    elif expression.is_type("map"):
        return "OBJECT"
    return self.datatype_sql(expression)


def _regexpilike_sql(self: Snowflake.Generator, expression: exp.RegexpILike) -> str:
    flag = expression.text("flag")

    if "i" not in flag:
        flag += "i"

    return self.func(
        "REGEXP_LIKE", expression.this, expression.expression, exp.Literal.string(flag)
    )


def _parse_convert_timezone(args: t.List) -> t.Union[exp.Anonymous, exp.AtTimeZone]:
    if len(args) == 3:
        return exp.Anonymous(this="CONVERT_TIMEZONE", expressions=args)
    return exp.AtTimeZone(this=seq_get(args, 1), zone=seq_get(args, 0))


def _parse_regexp_replace(args: t.List) -> exp.RegexpReplace:
    regexp_replace = exp.RegexpReplace.from_arg_list(args)

    if not regexp_replace.args.get("replacement"):
        regexp_replace.set("replacement", exp.Literal.string(""))

    return regexp_replace


def _show_parser(*args: t.Any, **kwargs: t.Any) -> t.Callable[[Snowflake.Parser], exp.Show]:
    def _parse(self: Snowflake.Parser) -> exp.Show:
        return self._parse_show_snowflake(*args, **kwargs)

    return _parse


def snowflake_unnest_select(expression: exp.Expression) -> exp.Expression:
    """
    Rewrite SELECTs of the form `SELECT UNNEST(expr)` (or EXPLODE) into
    `SELECT VALUE FROM TABLE(FLATTEN(INPUT => expr))` when there is no FROM clause.

    This prioritizes syntactic validity for Snowflake for the minimal case.
    """
    if not isinstance(expression, exp.Select):
        return expression

    if expression.args.get("from_"):
        return expression

    projections = expression.expressions
    if len(projections) != 1:
        return expression

    proj = projections[0]
    target = proj
    alias = None

    if isinstance(proj, exp.Alias):
        target = proj.this
        alias = proj.args.get("alias")

    if not isinstance(target, (exp.Explode, exp.Unnest)):
        return expression

    arg = target.args.get("this")
    if not arg and target.expressions:
        arg = target.expressions[0]
    if not arg:
        return expression

    flatten = exp.Anonymous(this="FLATTEN", expressions=[exp.Kwarg(this="INPUT", expression=arg.copy())])
    table = exp.Anonymous(this="TABLE", expressions=[flatten])

    value_expr = exp.column("VALUE")
    if alias:
        value_expr = exp.alias_(value_expr, alias)

    new_select = exp.select(value_expr).from_(table)
    return new_select

