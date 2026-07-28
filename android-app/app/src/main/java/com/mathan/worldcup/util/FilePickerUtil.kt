package com.mathan.worldcup.util

import android.net.Uri
import android.provider.OpenableColumns
import android.widget.Toast
import androidx.activity.compose.ManagedActivityResultLauncher
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalContext

const val MAX_FILE_BYTES = 2 * 1024 * 1024 // 2 MB

/**
 * Remembers a file picker backed by the Storage Access Framework (no runtime
 * storage permission required). Reads the chosen file, enforces the 2 MB limit,
 * and hands the bytes back via [onFileSelected]. Rejections surface as a toast.
 */
@Composable
fun rememberFilePicker(
    onFileSelected: (name: String, bytes: ByteArray, mime: String) -> Unit
): ManagedActivityResultLauncher<String, Uri?> {
    val context = LocalContext.current
    return rememberLauncherForActivityResult(
        ActivityResultContracts.GetContent()
    ) { uri: Uri? ->
        uri ?: return@rememberLauncherForActivityResult

        var displayName = "attachment"
        var size = -1L
        context.contentResolver.query(uri, null, null, null, null)?.use { cursor ->
            val nameIndex = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
            val sizeIndex = cursor.getColumnIndex(OpenableColumns.SIZE)
            if (cursor.moveToFirst()) {
                if (nameIndex >= 0) displayName = cursor.getString(nameIndex)
                if (sizeIndex >= 0 && !cursor.isNull(sizeIndex)) size = cursor.getLong(sizeIndex)
            }
        }

        if (size in (MAX_FILE_BYTES + 1)..Long.MAX_VALUE) {
            Toast.makeText(context, "File exceeds 2 MB limit", Toast.LENGTH_SHORT).show()
            return@rememberLauncherForActivityResult
        }

        val bytes = context.contentResolver.openInputStream(uri)?.use { it.readBytes() }
        if (bytes == null) {
            Toast.makeText(context, "Could not read file", Toast.LENGTH_SHORT).show()
            return@rememberLauncherForActivityResult
        }
        if (bytes.size > MAX_FILE_BYTES) {
            Toast.makeText(context, "File exceeds 2 MB limit", Toast.LENGTH_SHORT).show()
            return@rememberLauncherForActivityResult
        }

        val mime = context.contentResolver.getType(uri) ?: "application/octet-stream"
        onFileSelected(displayName, bytes, mime)
    }
}
