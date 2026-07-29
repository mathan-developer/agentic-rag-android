package com.mathan.worldcup.ui.components

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/**
 * Minimal Markdown renderer for the LLM answers we stream. Deliberately
 * dependency-free (Compose-Multiplatform markdown libraries track bleeding-edge
 * Compose runtime APIs and crash against our stable BOM).
 *
 * Supported block syntax, line by line:
 *   # / ## / ###        headings
 *   - / * / +           bullet list item
 *   1.                  numbered list item
 *   blank line          paragraph spacing
 * Inline syntax within any line: **bold**, *italic* / _italic_, `code`.
 *
 * Anything unrecognized renders as plain text, so partial markdown arriving
 * mid-stream never breaks.
 */
@Composable
fun MarkdownText(
    markdown: String,
    modifier: Modifier = Modifier
) {
    val lines = markdown.split("\n")
    Column(modifier = modifier) {
        lines.forEachIndexed { index, raw ->
            val line = raw.trimEnd()
            when {
                line.isBlank() -> Spacer(modifier = Modifier.height(6.dp))

                line.startsWith("### ") -> HeadingLine(line.removePrefix("### "), 16.sp)
                line.startsWith("## ") -> HeadingLine(line.removePrefix("## "), 18.sp)
                line.startsWith("# ") -> HeadingLine(line.removePrefix("# "), 20.sp)

                isBullet(line) -> BulletLine(bulletContent(line))

                isNumbered(line) -> {
                    val marker = line.substringBefore(".").trim()
                    NumberedLine(marker, line.substringAfter(". ", "").ifEmpty {
                        line.substringAfter(".").trim()
                    })
                }

                else -> Text(
                    text = parseInline(line),
                    style = MaterialTheme.typography.bodyLarge,
                    lineHeight = 24.sp
                )
            }
            if (index < lines.lastIndex && line.isNotBlank()) {
                Spacer(modifier = Modifier.height(2.dp))
            }
        }
    }
}

@Composable
private fun HeadingLine(text: String, size: androidx.compose.ui.unit.TextUnit) {
    Text(
        text = parseInline(text),
        style = MaterialTheme.typography.titleMedium.copy(
            fontWeight = FontWeight.Bold,
            fontSize = size
        ),
        modifier = Modifier.padding(top = 4.dp, bottom = 2.dp)
    )
}

@Composable
private fun BulletLine(content: String) {
    Row {
        Text("•  ", style = MaterialTheme.typography.bodyLarge)
        Text(
            text = parseInline(content),
            style = MaterialTheme.typography.bodyLarge,
            lineHeight = 24.sp
        )
    }
}

@Composable
private fun NumberedLine(marker: String, content: String) {
    Row {
        Text("$marker. ", style = MaterialTheme.typography.bodyLarge, fontWeight = FontWeight.Medium)
        Text(
            text = parseInline(content),
            style = MaterialTheme.typography.bodyLarge,
            lineHeight = 24.sp
        )
    }
}

private fun isBullet(line: String): Boolean =
    line.startsWith("- ") || line.startsWith("* ") || line.startsWith("+ ")

private fun bulletContent(line: String): String = line.substring(2)

private val NUMBERED = Regex("""^\d+\.\s+.*""")
private fun isNumbered(line: String): Boolean = NUMBERED.matches(line)

/**
 * Parse inline bold, italic, and inline-code markers into an AnnotatedString.
 * Handles double-asterisk bold, single-asterisk/underscore italic, and
 * backtick code. Single left-to-right scan; unmatched markers are emitted
 * literally so partial mid-stream markdown never breaks.
 */
private fun parseInline(text: String): AnnotatedString = buildAnnotatedString {
    var i = 0
    while (i < text.length) {
        val rest = text.substring(i)
        when {
            rest.startsWith("**") -> {
                val end = rest.indexOf("**", startIndex = 2)
                if (end > 2) {
                    withStyle(SpanStyle(fontWeight = FontWeight.Bold)) {
                        append(rest.substring(2, end))
                    }
                    i += end + 2
                } else {
                    append("**"); i += 2
                }
            }
            (rest.startsWith("*") || rest.startsWith("_")) -> {
                val marker = rest[0]
                val end = rest.indexOf(marker, startIndex = 1)
                if (end > 1) {
                    withStyle(SpanStyle(fontStyle = FontStyle.Italic)) {
                        append(rest.substring(1, end))
                    }
                    i += end + 1
                } else {
                    append(marker); i += 1
                }
            }
            rest.startsWith("`") -> {
                val end = rest.indexOf("`", startIndex = 1)
                if (end > 1) {
                    withStyle(SpanStyle(fontFamily = FontFamily.Monospace)) {
                        append(rest.substring(1, end))
                    }
                    i += end + 1
                } else {
                    append("`"); i += 1
                }
            }
            else -> {
                append(text[i]); i += 1
            }
        }
    }
}
