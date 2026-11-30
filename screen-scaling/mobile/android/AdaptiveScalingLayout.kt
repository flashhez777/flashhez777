package com.flash.adaptivescaling

import android.app.Activity
import android.hardware.display.DisplayManager
import android.os.Bundle
import android.view.Gravity
import android.view.ViewGroup
import android.view.WindowManager
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.FrameLayout
import kotlin.math.min

/**
 * App-window scaling companion. This deliberately does not attempt to alter
 * device-wide Android Display Size/Resolution settings.
 */
class AdaptiveScalingLayout(activity: Activity) : FrameLayout(activity) {
    private val content = FrameLayout(activity)

    init {
        setBackgroundColor(0xFF080808.toInt())
        content.setBackgroundColor(0xFF171717.toInt())
        addView(content, LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT))
    }

    fun setContent(view: android.view.View) {
        content.removeAllViews()
        content.addView(view, LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT))
    }

    fun applyContentScaling(level: String, sourceWidth: Int, sourceHeight: Int) {
        val targetWidth = width
        val targetHeight = height
        if (sourceWidth <= 0 || sourceHeight <= 0 || targetWidth <= 0 || targetHeight <= 0) return
        val fit = min(targetWidth.toFloat() / sourceWidth, targetHeight.toFloat() / sourceHeight)
        val sx: Float
        val sy: Float
        val effectiveMode = if (level == "by_gpu") "aspect_ratio" else level
        if (level == "by_gpu") content.setLayerType(android.view.View.LAYER_TYPE_HARDWARE, null)
        when (effectiveMode) {
            "aspect_ratio" -> { sx = fit; sy = fit }
            "stretched", "no_aspect_ratio" -> {
                sx = targetWidth.toFloat() / sourceWidth
                sy = targetHeight.toFloat() / sourceHeight
            }
            else -> throw IllegalArgumentException("Unknown scaling level: $level")
        }
        content.pivotX = targetWidth / 2f
        content.pivotY = targetHeight / 2f
        content.scaleX = sx
        content.scaleY = sy
        content.translationX = 0f
        content.translationY = 0f
    }

    fun requestWindowDisplayMode(activity: Activity, width: Int, height: Int, refreshHz: Float? = null): Boolean {
        val display = activity.display ?: return false
        val mode = display.supportedModes
            .filter { it.physicalWidth == width && it.physicalHeight == height }
            .let { choices ->
                if (refreshHz == null) choices.firstOrNull()
                else choices.minByOrNull { kotlin.math.abs(it.refreshRate - refreshHz) }
            } ?: return false
        val params = activity.window.attributes
        params.preferredDisplayModeId = mode.modeId
        if (refreshHz != null) params.preferredRefreshRate = refreshHz
        activity.window.attributes = params
        return true
    }
}

/** Minimal example Activity; integrate the layout in the actual phone app shell. */
class MainActivity : Activity() {
    private lateinit var scaling: AdaptiveScalingLayout
    private lateinit var status: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        scaling = AdaptiveScalingLayout(this)
        val panel = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(32, 32, 32, 32)
        }
        status = TextView(this).apply {
            text = "FLASH ADAPTIVE SCALING\nApplication-window profile"
            setTextColor(0xFFF7F5F0.toInt())
            textSize = 20f
            gravity = Gravity.CENTER
        }
        panel.addView(status, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        listOf("aspect_ratio", "stretched", "no_aspect_ratio", "by_gpu").forEach { level ->
            panel.addView(Button(this).apply {
                text = level
                setOnClickListener {
                    scaling.post {
                        scaling.applyContentScaling(level, 1080, 2400)
                        status.text = "FLASH ADAPTIVE SCALING\n$level\nApp content only"
                    }
                }
            }, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        }
        scaling.setContent(panel)
        setContentView(scaling)
    }
}
