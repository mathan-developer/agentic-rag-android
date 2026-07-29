package com.mathan.worldcup.util

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.platform.LocalContext
import androidx.core.content.FileProvider
import java.io.ByteArrayOutputStream
import java.io.File

private const val MAX_IMAGE_BYTES = MAX_FILE_BYTES // reuse the 2 MB app limit
private const val MAX_DIMENSION = 1280

/** Launches camera or gallery and returns the picked image via [onImage]. */
class ImagePicker(
    val launchCamera: () -> Unit,
    val launchGallery: () -> Unit
)

@Composable
fun rememberImagePicker(
    onImage: (name: String, bytes: ByteArray, mime: String) -> Unit
): ImagePicker {
    val context = LocalContext.current

    // Camera writes full-resolution output to a temp file via FileProvider.
    val cameraFile = remember {
        File.createTempFile("camera_", ".jpg", context.cacheDir)
    }
    val cameraUri = remember {
        FileProvider.getUriForFile(
            context, "${context.packageName}.fileprovider", cameraFile
        )
    }

    val cameraLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.TakePicture()
    ) { success ->
        if (!success) return@rememberLauncherForActivityResult
        val bytes = compressImage(cameraFile.readBytes())
        if (bytes == null) {
            Toast.makeText(context, "Could not read photo", Toast.LENGTH_SHORT).show()
        } else {
            onImage("camera_photo.jpg", bytes, "image/jpeg")
        }
    }

    // GetContent (SAF) instead of PickVisualMedia: the photo picker only lists
    // media-store-indexed photos, which hides downloads/emulator files. The
    // document picker shows every image, browsable by folder, no permissions.
    val galleryLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.GetContent()
    ) { uri: Uri? ->
        uri ?: return@rememberLauncherForActivityResult
        val raw = readBytes(context, uri)
        val bytes = raw?.let { compressImage(it) }
        if (bytes == null) {
            Toast.makeText(context, "Could not read image", Toast.LENGTH_SHORT).show()
        } else {
            onImage("gallery_image.jpg", bytes, "image/jpeg")
        }
    }

    return ImagePicker(
        launchCamera = { cameraLauncher.launch(cameraUri) },
        launchGallery = { galleryLauncher.launch("image/*") }
    )
}

private fun readBytes(context: Context, uri: Uri): ByteArray? =
    context.contentResolver.openInputStream(uri)?.use { it.readBytes() }

/**
 * Downscale to at most [MAX_DIMENSION] px on the long edge and re-encode as
 * JPEG, lowering quality until the result fits under the 2 MB upload limit.
 * Returns null if the data is not a decodable image.
 */
private fun compressImage(data: ByteArray): ByteArray? {
    val original = BitmapFactory.decodeByteArray(data, 0, data.size) ?: return null

    val scale = MAX_DIMENSION.toFloat() / maxOf(original.width, original.height)
    val bitmap = if (scale < 1f) {
        Bitmap.createScaledBitmap(
            original,
            (original.width * scale).toInt(),
            (original.height * scale).toInt(),
            true
        )
    } else original

    var quality = 90
    var result: ByteArray
    do {
        val out = ByteArrayOutputStream()
        bitmap.compress(Bitmap.CompressFormat.JPEG, quality, out)
        result = out.toByteArray()
        quality -= 10
    } while (result.size > MAX_IMAGE_BYTES && quality > 20)

    return if (result.size <= MAX_IMAGE_BYTES) result else null
}
