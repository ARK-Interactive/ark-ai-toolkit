#import <Foundation/Foundation.h>
#import <ARSDKReadingController.h>

@interface ReadingHooks : NSObject
@property(nonatomic, readonly) BOOL bookReady;
- (NSString *)prepare:(ARSDKBookClient *)book;
- (void)open:(ARSDKBookClient *)book
      reader:(ARSDKReadingController *)reader
     profile:(NSString *)profile;
- (void)close:(ARSDKReadingController *)reader;
- (void)onReadingEvent:(NSDictionary<NSString *, id> *)event;
@end
