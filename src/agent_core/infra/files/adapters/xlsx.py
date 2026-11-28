import csv
import io
from datetime import date, datetime, time
from typing import Any

from agent_core.domain.attachment import AttachmentWarningCode
from agent_core.domain.content_part import TextPart
from agent_core.domain.file_handling import (
    AdapterInput,
    AdapterRejected,
    AdapterResult,
    AdapterUnavailable,
    AdapterWarning,
    FileLimits,
)
from agent_core.infra.files.zip_guard import check_zip, reject_xml_doctypes


def _openpyxl() -> Any:
    try:
        import openpyxl
    except ImportError as exc:
        raise AdapterUnavailable(
            "XLSX support is not installed (pip install 'agent-core[xlsx]')."
        ) from exc

    return openpyxl


def _is_empty(value: Any) -> bool:
    return value is None or value == ""


def _format_cell(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"

    if isinstance(value, (datetime, date, time)):
        return value.isoformat()

    return str(value)


def _read_sheet(
    *,
    values_sheet: Any,
    formulas_sheet: Any,
    limits: FileLimits,
) -> tuple[list[list[str]], bool, bool, int]:
    """Read a bounded worksheet and inspect its formulas.

    Returns:
        Rows formatted for CSV, whether rows were cut, whether columns
        were cut, and the number of formulas without cached values.
    """

    values_rows = values_sheet.iter_rows(
        min_row=1,
        max_row=limits.max_rows + 1,
        max_col=limits.max_columns + 1,
        values_only=True,
    )

    formula_rows = formulas_sheet.iter_rows(
        min_row=1,
        max_row=limits.max_rows + 1,
        max_col=limits.max_columns + 1,
        values_only=True,
    )

    rows: list[list[Any]] = []
    rows_cut = False
    columns_cut = False
    uncached_formulas = 0

    for row_index, (values_row, formula_row) in enumerate(
        zip(values_rows, formula_rows, strict=False),
        start=1,
    ):
        for formula_value, cached_value in zip(formula_row, values_row, strict=False):
            if (
                isinstance(formula_value, str)
                and formula_value.startswith("=")
                and cached_value is None
            ):
                uncached_formulas += 1

        if row_index > limits.max_rows:
            if any(not _is_empty(value) for value in values_row):
                rows_cut = True

            continue

        if len(values_row) > limits.max_columns and not _is_empty(
            values_row[limits.max_columns]
        ):
            columns_cut = True

        rows.append(list(values_row[: limits.max_columns]))

    while rows and all(_is_empty(value) for value in rows[-1]):
        rows.pop()

    while rows:
        if any(not _is_empty(row[-1]) for row in rows if row):
            break

        for row in rows:
            if row:
                row.pop()

    formatted_rows = [[_format_cell(value) for value in row] for row in rows]

    return formatted_rows, rows_cut, columns_cut, uncached_formulas


def _csv_row(values: list[str]) -> str:
    """Render one row using the standard CSV writer."""

    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(values)

    return buffer.getvalue()


class XlsxAdapter:
    """Extract visible worksheet contents from XLSX and XLSM attachments."""

    name = "xlsx"

    def handle(self, request: AdapterInput) -> AdapterResult:
        openpyxl = _openpyxl()
        limits = request.limits

        check_zip(request.data, limits)
        reject_xml_doctypes(request.data, limits)

        workbook = None
        formula_workbook = None

        try:
            workbook = openpyxl.load_workbook(
                io.BytesIO(request.data),
                read_only=True,
                data_only=True,
            )

            formula_workbook = openpyxl.load_workbook(
                io.BytesIO(request.data),
                read_only=True,
                data_only=False,
            )

            hidden_count = sum(
                1 for sheet in workbook.worksheets if sheet.sheet_state != "visible"
            )

            visible_sheets = [
                sheet for sheet in workbook.worksheets if sheet.sheet_state == "visible"
            ]

            selected_sheets = visible_sheets[: limits.max_sheets]
            omitted_sheets = len(visible_sheets) - len(selected_sheets)

            warnings: list[AdapterWarning] = []

            if hidden_count:
                warnings.append(
                    AdapterWarning(
                        code=AttachmentWarningCode.HIDDEN_CONTENT_REMOVED,
                        message=f"{hidden_count} hidden sheets were skipped.",
                    )
                )

            if omitted_sheets:
                warnings.append(
                    AdapterWarning(
                        code=AttachmentWarningCode.SHEET_LIMIT,
                        message=(
                            f"{omitted_sheets} visible sheets were omitted "
                            f"because the maximum is {limits.max_sheets}."
                        ),
                    )
                )

            output: list[str] = []
            output_chars = 0
            output_truncated = False
            uncached_formulas = 0

            for sheet in selected_sheets:
                formula_sheet = formula_workbook[sheet.title]

                rows, rows_cut, columns_cut, formula_count = _read_sheet(
                    values_sheet=sheet,
                    formulas_sheet=formula_sheet,
                    limits=limits,
                )

                uncached_formulas += formula_count

                if rows_cut or columns_cut:
                    cut_details: list[str] = []

                    if rows_cut:
                        cut_details.append("additional rows")

                    if columns_cut:
                        cut_details.append("additional columns")

                    warnings.append(
                        AdapterWarning(
                            code=AttachmentWarningCode.TRUNCATED,
                            message=(
                                f"Sheet '{sheet.title}' was truncated: "
                                f"{' and '.join(cut_details)} "
                                f"exceeded the configured limits."
                            ),
                        )
                    )

                row_count = len(rows)
                suffix = " of more" if rows_cut else ""

                header = f"## Sheet: {sheet.title} (rows 1-{row_count}{suffix})\n"

                if output_chars + len(header) > limits.max_text_chars:
                    output_truncated = True
                else:
                    output.append(header)
                    output_chars += len(header)

                if not output_truncated:
                    for row in rows:
                        chunk = _csv_row(row)

                        if output_chars + len(chunk) > limits.max_text_chars:
                            output_truncated = True
                            break

                        output.append(chunk)
                        output_chars += len(chunk)

                if output_truncated:
                    warnings.append(
                        AdapterWarning(
                            code=AttachmentWarningCode.TRUNCATED,
                            message=(
                                f"Workbook text exceeded the maximum "
                                f"character limit of {limits.max_text_chars} "
                                f"while rendering sheet '{sheet.title}'. "
                                "Remaining content was omitted."
                            ),
                        )
                    )
                    break

            if uncached_formulas:
                warnings.append(
                    AdapterWarning(
                        code=AttachmentWarningCode.FORMULA_NOT_CACHED,
                        message=(
                            f"{uncached_formulas} formula cells have no "
                            "cached value; the file was never calculated."
                        ),
                    )
                )

            return AdapterResult(
                parts=(TextPart("".join(output)),),
                warnings=tuple(warnings),
            )

        except AdapterRejected:
            raise

        except Exception as exc:
            raise AdapterRejected("the spreadsheet is corrupt or unreadable") from exc

        finally:
            if formula_workbook is not None:
                formula_workbook.close()

            if workbook is not None:
                workbook.close()
