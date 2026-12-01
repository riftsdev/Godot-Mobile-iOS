// Compiled with ARC in the iOS editor. WebKit owns the independent WebAssembly heap.
#import <UIKit/UIKit.h>
#import <WebKit/WebKit.h>
#include "editor/run/editor_run_bar.h"
#include "editor/editor_node.h"
#include "editor/editor_log.h"

@interface GDMPlayerDelegate : NSObject <WKNavigationDelegate, WKScriptMessageHandler>
@property(nonatomic, weak) WKWebView *player;
@property(nonatomic, strong) NSURL *entry;
@end

static WKWebView *player;
static GDMPlayerDelegate *playerDelegate;

@implementation GDMPlayerDelegate
- (void)finish:(WKWebView *)view message:(NSString *)message {
	if (!view || view != self.player || view != player) {
		return;
	}
	if (message.length) {
		EditorNode::get_log()->add_message(String::utf8(message.UTF8String), EditorLog::MSG_TYPE_ERROR);
	}
	EditorRunBar::get_singleton()->stop_playing();
}

- (void)userContentController:(WKUserContentController *)controller didReceiveScriptMessage:(WKScriptMessage *)message {
	if (!message.frameInfo.isMainFrame || ![message.body isKindOfClass:NSString.class]) {
		return;
	}
	[self finish:message.webView message:[message.body isEqual:@"exit"] ? nil : message.body];
}

- (void)webViewWebContentProcessDidTerminate:(WKWebView *)view {
	[self finish:view message:@"O iOS encerrou o runtime WebKit. Verifique o uso de memória do projeto."];
}

- (void)webView:(WKWebView *)view didFailProvisionalNavigation:(WKNavigation *)navigation withError:(NSError *)error {
	if (error.code != NSURLErrorCancelled) {
		[self finish:view message:error.localizedDescription];
	}
}
- (void)webView:(WKWebView *)view didFailNavigation:(WKNavigation *)navigation withError:(NSError *)error {
	[self webView:view didFailProvisionalNavigation:navigation withError:error];
}
- (void)webView:(WKWebView *)view decidePolicyForNavigationAction:(WKNavigationAction *)action decisionHandler:(void (^)(WKNavigationActionPolicy))decide {
	NSURL *url = action.request.URL;
	BOOL local = [url.scheme isEqual:self.entry.scheme] && [url.host isEqual:self.entry.host] && [url.port isEqual:self.entry.port] && [url.path isEqual:self.entry.path];
	decide(local ? WKNavigationActionPolicyAllow : WKNavigationActionPolicyCancel);
}
@end

bool gdm_player_open(const String &p_url) {
	UIView *host = UIApplication.sharedApplication.delegate.window.rootViewController.view;
	NSURL *url = [NSURL URLWithString:[NSString stringWithUTF8String:p_url.utf8().get_data()]];
	if (!host || !url || player) {
		return false;
	}
	WKWebViewConfiguration *config = [WKWebViewConfiguration new];
	config.websiteDataStore = WKWebsiteDataStore.nonPersistentDataStore;
	config.allowsInlineMediaPlayback = YES;
	config.mediaTypesRequiringUserActionForPlayback = WKAudiovisualMediaTypeNone;
	playerDelegate = [GDMPlayerDelegate new];
	playerDelegate.entry = url;
	[config.userContentController addScriptMessageHandler:playerDelegate name:@"godotPlayer"];
	player = [[WKWebView alloc] initWithFrame:CGRectZero configuration:config];
	playerDelegate.player = player;
	player.hidden = YES;
	player.navigationDelegate = playerDelegate;
	player.scrollView.scrollEnabled = NO;
	[host addSubview:player];
	[player loadRequest:[NSURLRequest requestWithURL:url]];
	return true;
}

void gdm_player_layout(Rect2 rect, Size2 screen, bool visible) {
	if (!player) {
		return;
	}
	player.hidden = !visible || !screen.x || !screen.y;
	if (!player.hidden) {
		CGSize size = player.superview.bounds.size;
		CGFloat sx = size.width / screen.x, sy = size.height / screen.y;
		CGRect frame = CGRectMake(rect.position.x * sx, rect.position.y * sy, rect.size.x * sx, rect.size.y * sy);
		if (!CGRectEqualToRect(frame, player.frame)) {
			player.frame = frame;
		}
	}
}

void gdm_player_close() {
	[player.configuration.userContentController removeScriptMessageHandlerForName:@"godotPlayer"];
	player.navigationDelegate = nil;
	[player stopLoading];
	[player removeFromSuperview];
	player = nil;
	playerDelegate = nil;
}
