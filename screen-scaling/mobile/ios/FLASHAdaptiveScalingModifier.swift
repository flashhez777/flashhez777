import SwiftUI

/// Application-view scaling only. The by_gpu profile uses the platform's
/// GPU/compositor-backed view transform, not a physical panel driver setting.
/// iOS does not expose a public API for changing device-wide Display Zoom.
public struct FLASHAdaptiveScalingModifier: ViewModifier {
    public let level: String
    public let sourceSize: CGSize

    public init(level: String, sourceSize: CGSize) {
        self.level = level
        self.sourceSize = sourceSize
    }

    public func body(content: Content) -> some View {
        GeometryReader { proxy in
            let target = proxy.size
            let sx = sourceSize.width > 0 ? target.width / sourceSize.width : 1
            let sy = sourceSize.height > 0 ? target.height / sourceSize.height : 1
            let fit = min(sx, sy)
            let useAspect = level == "aspect_ratio" || level == "by_gpu"
            content
                .frame(width: target.width, height: target.height)
                .scaleEffect(x: useAspect ? fit : sx, y: useAspect ? fit : sy, anchor: .center)
                .clipped()
        }
    }
}

public extension View {
    func flashAdaptiveScaling(level: String, sourceSize: CGSize) -> some View {
        modifier(FLASHAdaptiveScalingModifier(level: level, sourceSize: sourceSize))
    }
}
