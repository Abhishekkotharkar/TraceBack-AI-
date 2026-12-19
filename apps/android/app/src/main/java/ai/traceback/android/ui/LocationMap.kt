package ai.traceback.android.ui

import android.content.Context
import android.os.Bundle
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.Alignment
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.MyLocation
import androidx.compose.material.icons.filled.Remove
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import ai.traceback.android.features.LocationObservation
import org.maplibre.android.MapLibre
import org.maplibre.android.camera.CameraPosition
import org.maplibre.android.camera.CameraUpdateFactory
import org.maplibre.android.geometry.LatLng
import org.maplibre.android.maps.MapLibreMap
import org.maplibre.android.maps.MapView
import org.maplibre.android.style.layers.CircleLayer
import org.maplibre.android.style.layers.FillLayer
import org.maplibre.android.style.layers.LineLayer
import org.maplibre.android.style.layers.PropertyFactory.circleColor
import org.maplibre.android.style.layers.PropertyFactory.circleRadius
import org.maplibre.android.style.layers.PropertyFactory.circleStrokeColor
import org.maplibre.android.style.layers.PropertyFactory.circleStrokeWidth
import org.maplibre.android.style.layers.PropertyFactory.fillColor
import org.maplibre.android.style.layers.PropertyFactory.fillOpacity
import org.maplibre.android.style.layers.PropertyFactory.lineColor
import org.maplibre.android.style.layers.PropertyFactory.lineWidth
import org.maplibre.android.style.sources.GeoJsonSource
import org.json.JSONArray
import org.json.JSONObject
import kotlin.math.cos
import kotlin.math.sin

private const val STYLE_URL = "https://tiles.openfreemap.org/styles/liberty"
private const val TILE_DISCLOSURE_PREFERENCES = "map_tile_disclosure"
private const val ACCEPTED_STYLE_URL = "accepted_style_url"

@Composable
fun LocationMap(observations: List<LocationObservation>, modifier: Modifier = Modifier, height: Dp? = 340.dp) {
    val context = LocalContext.current
    val preferences = remember(context) { context.getSharedPreferences(TILE_DISCLOSURE_PREFERENCES, Context.MODE_PRIVATE) }
    val accepted = remember(preferences) { mutableStateOf(preferences.getString(ACCEPTED_STYLE_URL, null) == STYLE_URL) }
    val mapModifier = modifier.fillMaxWidth().then(if (height != null) Modifier.height(height) else Modifier.fillMaxSize())

    // The MapView may fetch style, glyph and tile URLs during construction. Keep it
    // out of composition until the owner has accepted this exact provider/style.
    if (!accepted.value) {
        Box(mapModifier, contentAlignment = Alignment.Center) {
            Surface(color = MaterialTheme.colorScheme.surfaceContainer, shape = MaterialTheme.shapes.large) {
                Column(Modifier.padding(16.dp)) {
                    Text(
                        if (observations.isEmpty()) "Map is off" else "Location report available",
                        style = MaterialTheme.typography.titleMedium
                    )
                    Spacer(Modifier.size(8.dp))
                    Text(
                        "Map tiles use OpenFreeMap (tiles.openfreemap.org). Loading the map shares the viewed area with this provider. Your TraceBack account and device ID are not added to tile requests.",
                        style = MaterialTheme.typography.bodySmall
                    )
                    Spacer(Modifier.size(8.dp))
                    Button(onClick = {
                        preferences.edit().putString(ACCEPTED_STYLE_URL, STYLE_URL).apply()
                        accepted.value = true
                    }) { Text("Load map tiles") }
                }
            }
        }
        return
    }

    val lifecycleOwner = LocalLifecycleOwner.current
    val currentMap = remember { mutableStateOf<MapLibreMap?>(null) }
    val mapView = remember(context) { createMapView(context) { map -> currentMap.value = map } }

    DisposableEffect(lifecycleOwner, mapView) {
        val observer = LifecycleEventObserver { _, event ->
            when (event) {
                Lifecycle.Event.ON_START -> mapView.onStart()
                Lifecycle.Event.ON_RESUME -> mapView.onResume()
                Lifecycle.Event.ON_PAUSE -> mapView.onPause()
                Lifecycle.Event.ON_STOP -> mapView.onStop()
                else -> Unit
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose {
            lifecycleOwner.lifecycle.removeObserver(observer)
            mapView.onPause()
            mapView.onStop()
            mapView.onDestroy()
            currentMap.value = null
        }
    }

    LaunchedEffect(currentMap.value, observations) {
        currentMap.value?.let { map -> renderReports(map, observations) }
    }

    Box(mapModifier) {
        AndroidView(factory = { mapView }, modifier = Modifier.fillMaxSize())
        Surface(
            modifier = Modifier.align(androidx.compose.ui.Alignment.CenterEnd).padding(12.dp),
            shape = MaterialTheme.shapes.medium,
            tonalElevation = 4.dp,
            color = MaterialTheme.colorScheme.surface.copy(alpha = 0.96f)
        ) {
            Column {
                IconButton(
                    enabled = currentMap.value != null,
                    onClick = { currentMap.value?.animateCamera(CameraUpdateFactory.zoomIn()) }
                ) {
                    Icon(Icons.Default.Add, contentDescription = "Zoom in")
                }
                IconButton(
                    enabled = currentMap.value != null,
                    onClick = { currentMap.value?.animateCamera(CameraUpdateFactory.zoomOut()) }
                ) {
                    Icon(Icons.Default.Remove, contentDescription = "Zoom out")
                }
                IconButton(
                    enabled = currentMap.value != null && observations.isNotEmpty(),
                    onClick = { currentMap.value?.let { renderReports(it, observations) } }
                ) {
                    Icon(Icons.Default.MyLocation, contentDescription = "Center on location")
                }
            }
        }
    }
}

private fun createMapView(context: Context, onReady: (MapLibreMap) -> Unit): MapView {
    MapLibre.getInstance(context.applicationContext)
    return MapView(context).apply {
        onCreate(Bundle())
        getMapAsync { map ->
            map.setStyle(STYLE_URL) { onReady(map) }
        }
    }
}

private fun renderReports(map: MapLibreMap, reports: List<LocationObservation>) {
    val style = map.style ?: return
    val features = reports.map { report ->
        val coords = circleCoordinates(report.longitude, report.latitude, report.accuracyM.coerceAtLeast(1.0))
        JSONObject()
            .put("type", "Feature")
            .put("properties", JSONObject().put("local", report.localOnly).put("fresh", report.fresh))
            .put("geometry", JSONObject().put("type", "Polygon").put("coordinates", JSONArray().put(coords)))
    }
    val pointFeatures = reports.map { report ->
        JSONObject()
            .put("type", "Feature")
            .put("properties", JSONObject().put("local", report.localOnly).put("fresh", report.fresh))
            .put("geometry", JSONObject().put("type", "Point").put("coordinates", JSONArray().put(report.longitude).put(report.latitude)))
    }
    val areaData = featureCollection(features)
    val pointData = featureCollection(pointFeatures)
    val areaSource = style.getSourceAs<GeoJsonSource>("recovery-accuracy-source")
    if (areaSource == null) {
        style.addSource(GeoJsonSource("recovery-accuracy-source", areaData))
        style.addLayer(FillLayer("recovery-accuracy-fill", "recovery-accuracy-source").withProperties(fillColor("#0F8B8D"), fillOpacity(0.18f)))
        style.addLayer(LineLayer("recovery-accuracy-outline", "recovery-accuracy-source").withProperties(lineColor("#0F8B8D"), lineWidth(1.5f)))
        style.addSource(GeoJsonSource("recovery-location-source", pointData))
        style.addLayer(CircleLayer("recovery-location-points", "recovery-location-source").withProperties(circleColor("#1769AA"), circleRadius(7f), circleStrokeColor("#FFFFFF"), circleStrokeWidth(2f)))
    } else {
        areaSource.setGeoJson(areaData)
        style.getSourceAs<GeoJsonSource>("recovery-location-source")?.setGeoJson(pointData)
    }
    reports.firstOrNull()?.let { latest ->
        map.animateCamera(CameraUpdateFactory.newCameraPosition(CameraPosition.Builder()
            .target(LatLng(latest.latitude, latest.longitude)).zoom(15.0).build()), 350)
    }
}

private fun featureCollection(features: List<JSONObject>) = JSONObject()
    .put("type", "FeatureCollection")
    .put("features", JSONArray().apply { features.forEach(::put) })
    .toString()

private fun circleCoordinates(longitude: Double, latitude: Double, radiusMeters: Double): JSONArray {
    val earthRadius = 6_371_000.0
    val angular = radiusMeters / earthRadius
    val lat1 = Math.toRadians(latitude)
    val lon1 = Math.toRadians(longitude)
    val ring = JSONArray()
    for (step in 0..64) {
        val bearing = 2.0 * Math.PI * step / 64.0
        val lat2 = kotlin.math.asin(sin(lat1) * kotlin.math.cos(angular) + cos(lat1) * sin(angular) * cos(bearing))
        val lon2 = lon1 + kotlin.math.atan2(sin(bearing) * sin(angular) * cos(lat1), kotlin.math.cos(angular) - sin(lat1) * sin(lat2))
        ring.put(JSONArray().put(Math.toDegrees(lon2)).put(Math.toDegrees(lat2)))
    }
    return ring
}
