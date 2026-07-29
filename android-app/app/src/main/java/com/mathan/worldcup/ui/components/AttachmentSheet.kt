package com.mathan.worldcup.ui.components

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AttachFile
import androidx.compose.material.icons.filled.PhotoCamera
import androidx.compose.material.icons.filled.PhotoLibrary
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.ListItem
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.mathan.worldcup.util.ImagePicker

/**
 * Shared attachment bottom sheet: camera + gallery via the caller's
 * [ImagePicker], plus an optional "Browse files" row for screens that also
 * accept documents.
 *
 * The [imagePicker] must be created at the *screen* level (rememberImagePicker),
 * not inside this sheet: the sheet leaves composition when dismissed, and an
 * activity-result launcher created here would be disposed before the picked
 * image comes back.
 */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AttachmentSheet(
    onDismiss: () -> Unit,
    imagePicker: ImagePicker,
    onBrowseFiles: (() -> Unit)? = null
) {
    ModalBottomSheet(onDismissRequest = onDismiss) {
        ListItem(
            headlineContent = { Text("Take a photo") },
            supportingContent = { Text("Use the camera") },
            leadingContent = {
                Icon(Icons.Default.PhotoCamera, contentDescription = null)
            },
            modifier = Modifier.clickable {
                onDismiss()
                imagePicker.launchCamera()
            }
        )
        ListItem(
            headlineContent = { Text("Choose from gallery") },
            supportingContent = { Text("Pick an existing photo") },
            leadingContent = {
                Icon(Icons.Default.PhotoLibrary, contentDescription = null)
            },
            modifier = Modifier.clickable {
                onDismiss()
                imagePicker.launchGallery()
            }
        )
        if (onBrowseFiles != null) {
            ListItem(
                headlineContent = { Text("Browse files") },
                supportingContent = { Text("PDF, text, CSV or image") },
                leadingContent = {
                    Icon(Icons.Default.AttachFile, contentDescription = null)
                },
                modifier = Modifier.clickable {
                    onDismiss()
                    onBrowseFiles()
                }
            )
        }
        Spacer(modifier = Modifier.height(32.dp))
    }
}
