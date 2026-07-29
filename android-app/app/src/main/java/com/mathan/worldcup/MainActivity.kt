package com.mathan.worldcup

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Restaurant
import androidx.compose.material.icons.filled.SportsSoccer
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import com.mathan.worldcup.ui.screens.AiScreen
import com.mathan.worldcup.ui.screens.FridgeChefScreen
import com.mathan.worldcup.ui.theme.WorldCupTheme
import dagger.hilt.android.AndroidEntryPoint

private enum class AppTab(val label: String) {
    WorldCup("World Cup"),
    FridgeChef("Fridge Chef")
}

@AndroidEntryPoint
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            WorldCupTheme {
                Surface(
                    modifier = Modifier.fillMaxSize(),
                    color = MaterialTheme.colorScheme.background
                ) {
                    var selectedTab by rememberSaveable { mutableStateOf(AppTab.WorldCup) }

                    Scaffold(
                        bottomBar = {
                            NavigationBar {
                                AppTab.entries.forEach { tab ->
                                    NavigationBarItem(
                                        selected = selectedTab == tab,
                                        onClick = { selectedTab = tab },
                                        icon = {
                                            Icon(
                                                imageVector = when (tab) {
                                                    AppTab.WorldCup -> Icons.Default.SportsSoccer
                                                    AppTab.FridgeChef -> Icons.Default.Restaurant
                                                },
                                                contentDescription = tab.label
                                            )
                                        },
                                        label = { Text(tab.label) }
                                    )
                                }
                            }
                        }
                    ) { padding ->
                        // Each screen keeps its answer across tab switches via
                        // its own activity-scoped Hilt ViewModel.
                        Box(modifier = Modifier.padding(padding)) {
                            when (selectedTab) {
                                AppTab.WorldCup -> AiScreen()
                                AppTab.FridgeChef -> FridgeChefScreen()
                            }
                        }
                    }
                }
            }
        }
    }
}
