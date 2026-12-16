#import "ReadingHooks.h"

@interface ReadingHooks ()
@property(nonatomic, copy) NSString *requestID;
@property(nonatomic, readwrite) BOOL bookReady;
@end

@implementation ReadingHooks

- (NSString *)prepare:(ARSDKBookClient *)book {
    self.bookReady = NO;
    return [book prepareWithProgress:nil completion:^(NSDictionary *receipt, NSError *error) {
        if (error) {
            NSLog(@"Prepare failed: %@", error.userInfo[@"reason"]);
            return;
        }
        self.bookReady = [receipt[@"phase"] isEqual:@"ready"];
        if (self.bookReady) NSLog(@"Book ready: %@", receipt[@"revision"]);
    }];
}

- (void)open:(ARSDKBookClient *)book
      reader:(ARSDKReadingController *)reader
     profile:(NSString *)profile {
    if (!self.bookReady || self.requestID.length) return;
    NSString *accepted = [reader openBook:book captureProfile:profile];
    if (accepted) self.requestID = accepted;
}

- (void)close:(ARSDKReadingController *)reader {
    if (self.requestID.length) [reader close:self.requestID];
}

- (void)onReadingEvent:(NSDictionary<NSString *, id> *)event {
    NSString *phase = event[@"phase"];
    NSString *requestID = event[@"requestId"];
    if ([phase isEqualToString:@"openRejected"]) {
        NSLog(@"Open rejected: %@", event[@"reason"]);
        return;
    }
    // The first callback may run while openBook: is still on the stack.
    if ([phase isEqualToString:@"acquiring"] && requestID.length && !self.requestID.length) {
        self.requestID = requestID;
    }
    if (![requestID isEqualToString:self.requestID]) return;
    NSLog(@"Reading phase: %@", phase);
    if ([event[@"terminal"] boolValue]) self.requestID = nil;
}

@end
