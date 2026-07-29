package com.mathan.worldcup.ui.screens

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Clear
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.ErrorOutline
import androidx.compose.material.icons.filled.Image
import androidx.compose.material.icons.filled.Restaurant
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.ExperimentalComposeUiApi
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.hilt.navigation.compose.hiltViewModel
import com.mathan.worldcup.ui.components.MarkdownText
import com.mathan.worldcup.redux.chef.ChefAction
import com.mathan.worldcup.redux.chef.ChefState
import com.mathan.worldcup.ui.components.AttachmentSheet
import com.mathan.worldcup.util.rememberImagePicker
import com.mathan.worldcup.viewmodel.ChefViewModel

private const val DEFAULT_QUESTION = "What can I cook with these ingredients?"

@Composable
fun FridgeChefScreen(viewModel: ChefViewModel = hiltViewModel()) {
    val state by viewModel.state.collectAsState()

    FridgeChefContent(
        state = state,
        onCook = { viewModel.dispatch(ChefAction.Cook(it)) },
        onAttachImage = { name, bytes, mime ->
            viewModel.dispatch(ChefAction.AttachImage(name, bytes, mime))
        },
        onClearImage = { viewModel.dispatch(ChefAction.ClearImage) },
        onClear = { viewModel.dispatch(ChefAction.ClearAnswer) }
    )
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalComposeUiApi::class)
@Composable
fun FridgeChefContent(
    state: ChefState,
    onCook: (String) -> Unit,
    onAttachImage: (String, ByteArray, String) -> Unit = { _, _, _ -> },
    onClearImage: () -> Unit = {},
    onClear: () -> Unit = {}
) {
    var inputText by remember { mutableStateOf("") }
    var showAttachSheet by remember { mutableStateOf(false) }
    val scrollState = rememberScrollState()
    val keyboardController = LocalSoftwareKeyboardController.current

    // Created at screen level so the launcher survives the sheet dismissing.
    val imagePicker = rememberImagePicker(onImage = onAttachImage)

    Scaffold(
        topBar = {
            CenterAlignedTopAppBar(
                title = {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(
                            imageVector = Icons.Default.Restaurant,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.primary,
                            modifier = Modifier.size(24.dp)
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Text(
                            "Fridge Chef",
                            style = MaterialTheme.typography.titleLarge.copy(
                                fontWeight = FontWeight.Bold,
                                letterSpacing = 1.sp
                            )
                        )
                    }
                },
                colors = TopAppBarDefaults.centerAlignedTopAppBarColors(
                    containerColor = Color.Transparent
                )
            )
        }
    ) { padding ->
        Column(
            modifier = Modifier
                .padding(padding)
                .fillMaxSize()
                .background(
                    brush = Brush.verticalGradient(
                        colors = listOf(
                            MaterialTheme.colorScheme.surface,
                            MaterialTheme.colorScheme.tertiaryContainer.copy(alpha = 0.1f)
                        )
                    )
                )
        ) {
            Box(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp)
            ) {
                if (state.answer.isEmpty() && !state.isLoading && state.error == null) {
                    Column(
                        modifier = Modifier.align(Alignment.Center),
                        horizontalAlignment = Alignment.CenterHorizontally
                    ) {
                        Icon(
                            imageVector = Icons.Default.Restaurant,
                            contentDescription = null,
                            modifier = Modifier.size(64.dp),
                            tint = MaterialTheme.colorScheme.primary.copy(alpha = 0.3f)
                        )
                        Spacer(modifier = Modifier.height(16.dp))
                        Text(
                            "List your ingredients or snap your fridge\nI'll suggest recipe!",
                            style = MaterialTheme.typography.bodyLarge,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                } else {
                    Column(
                        modifier = Modifier
                            .fillMaxSize()
                            .verticalScroll(scrollState)
                            .padding(vertical = 16.dp)
                    ) {
                        AnimatedVisibility(visible = state.error != null) {
                            Card(
                                colors = CardDefaults.cardColors(
                                    containerColor = MaterialTheme.colorScheme.errorContainer
                                ),
                                modifier = Modifier.fillMaxWidth().padding(bottom = 16.dp)
                            ) {
                                Row(
                                    modifier = Modifier.padding(12.dp),
                                    verticalAlignment = Alignment.CenterVertically
                                ) {
                                    Icon(Icons.Default.ErrorOutline, contentDescription = "Error")
                                    Spacer(modifier = Modifier.width(8.dp))
                                    Text(
                                        text = state.error ?: "Unknown error",
                                        style = MaterialTheme.typography.bodyMedium
                                    )
                                }
                            }
                        }

                        ElevatedCard(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(24.dp),
                            colors = CardDefaults.elevatedCardColors(
                                containerColor = MaterialTheme.colorScheme.surface
                            )
                        ) {
                            Column(modifier = Modifier.padding(20.dp)) {
                                Text(
                                    text = "Chef's suggestion",
                                    style = MaterialTheme.typography.labelLarge,
                                    color = MaterialTheme.colorScheme.primary,
                                    fontWeight = FontWeight.Bold
                                )
                                Spacer(modifier = Modifier.height(12.dp))

                                if (state.isLoading) {
                                    LinearProgressIndicator(
                                        modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(2.dp))
                                    )
                                    Spacer(modifier = Modifier.height(8.dp))
                                }

                                if (state.isLoading && state.answer.isEmpty()) {
                                    Text(
                                        text = "Checking the pantry...",
                                        style = MaterialTheme.typography.bodyLarge,
                                        lineHeight = 24.sp
                                    )
                                } else {
                                    MarkdownText(markdown = state.answer)
                                }
                            }
                        }

                        Spacer(modifier = Modifier.height(100.dp))
                    }
                }
            }

            Surface(
                tonalElevation = 8.dp,
                shadowElevation = 8.dp,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(topStart = 32.dp, topEnd = 32.dp)
            ) {
                Column(
                    modifier = Modifier
                        .padding(horizontal = 16.dp, vertical = 20.dp)
                        .navigationBarsPadding()
                        .imePadding()
                ) {
                    AnimatedVisibility(visible = state.imageName != null) {
                        InputChip(
                            selected = true,
                            onClick = {},
                            label = {
                                Text(text = state.imageName ?: "", maxLines = 1)
                            },
                            leadingIcon = {
                                Icon(
                                    Icons.Default.Image,
                                    contentDescription = null,
                                    modifier = Modifier.size(18.dp)
                                )
                            },
                            trailingIcon = {
                                IconButton(
                                    onClick = onClearImage,
                                    modifier = Modifier.size(18.dp)
                                ) {
                                    Icon(Icons.Default.Close, contentDescription = "Remove image")
                                }
                            },
                            modifier = Modifier.padding(bottom = 8.dp)
                        )
                    }

                    Row(verticalAlignment = Alignment.CenterVertically) {
                        IconButton(onClick = { showAttachSheet = true }) {
                            Icon(Icons.Default.Add, contentDescription = "Attach photo")
                        }

                        OutlinedTextField(
                            value = inputText,
                            onValueChange = { inputText = it },
                            placeholder = { Text("e.g. paneer, spinach, eggs") },
                            modifier = Modifier.weight(1f),
                            shape = RoundedCornerShape(28.dp),
                            trailingIcon = {
                                if (inputText.isNotEmpty()) {
                                    IconButton(onClick = {
                                        inputText = ""
                                        onClear()
                                    }) {
                                        Icon(Icons.Default.Clear, contentDescription = "Clear")
                                    }
                                }
                            },
                            maxLines = 4,
                            colors = OutlinedTextFieldDefaults.colors(
                                unfocusedContainerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.3f),
                                focusedContainerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.3f),
                            )
                        )

                        Spacer(modifier = Modifier.width(8.dp))

                        FloatingActionButton(
                            onClick = {
                                val hasImage = state.imageName != null
                                if (inputText.isNotBlank() || hasImage) {
                                    keyboardController?.hide()
                                    onCook(inputText.ifBlank { DEFAULT_QUESTION })
                                }
                            },
                            containerColor = MaterialTheme.colorScheme.primary,
                            contentColor = MaterialTheme.colorScheme.onPrimary,
                            shape = RoundedCornerShape(16.dp),
                            elevation = FloatingActionButtonDefaults.elevation(0.dp, 0.dp),
                            modifier = Modifier.size(52.dp)
                        ) {
                            Icon(Icons.AutoMirrored.Filled.Send, contentDescription = "Send")
                        }
                    }
                }
            }
        }
    }

    if (showAttachSheet) {
        AttachmentSheet(
            onDismiss = { showAttachSheet = false },
            imagePicker = imagePicker
        )
    }
}

@Preview(showBackground = true)
@Composable
fun FridgeChefContentPreview() {
    MaterialTheme {
        FridgeChefContent(
            state = ChefState(
                answer = "With paneer, spinach and curd you can make Palak Paneer! " +
                    "Here's how...\n\nNutrition: ~520 kcal, 32g protein per serving.",
                isLoading = false
            ),
            onCook = {}
        )
    }
}
