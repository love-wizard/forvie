#import <UIKit/UIKit.h>

extern "C" void WildboundHaptic(int style) {
    UIImpactFeedbackStyle impact = UIImpactFeedbackStyleLight;
    if (style == 0) impact = UIImpactFeedbackStyleSoft;
    if (style == 2) impact = UIImpactFeedbackStyleMedium;
    UIImpactFeedbackGenerator *generator = [[UIImpactFeedbackGenerator alloc] initWithStyle:impact];
    [generator impactOccurred];
}
