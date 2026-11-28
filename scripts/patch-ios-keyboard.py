"""Apply the iOS editor keyboard dismissal patch to Godot 4.5-stable."""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "drivers/apple_embedded/keyboard_input_view.mm"
source = path.read_text(encoding="utf-8")
marker = "// Godot Mobile iOS: keyboard dismissal accessory."
if marker in source:
    print("Keyboard accessory patch already applied.")
    sys.exit(0)
anchor = "\tself.delegate = self;\n"
if source.count(anchor) != 1:
    raise SystemExit("Unexpected upstream keyboard implementation.")
addition = """
	// Godot Mobile iOS: keyboard dismissal accessory.
	UIToolbar *toolbar = [[UIToolbar alloc] initWithFrame:CGRectMake(0, 0, 320, 44)];
	toolbar.autoresizingMask = UIViewAutoresizingFlexibleWidth;
	UIBarButtonItem *space = [[UIBarButtonItem alloc] initWithBarButtonSystemItem:UIBarButtonSystemItemFlexibleSpace target:nil action:nil];
	UIBarButtonItem *done = [[UIBarButtonItem alloc] initWithTitle:@"Concluir" style:UIBarButtonItemStyleDone target:self action:@selector(godot_mobile_dismissKeyboard:)];
	toolbar.items = @[space, done];
	[toolbar sizeToFit];
	self.inputAccessoryView = toolbar;
"""
method_anchor = "// MARK: Keyboard\n"
if source.count(method_anchor) != 1:
    raise SystemExit("Unexpected upstream keyboard methods.")
method = """
- (void)godot_mobile_dismissKeyboard:(UIBarButtonItem *)sender {
	(void)sender;
	[self resignFirstResponder];
}

"""
# Declare the selector before it is referenced by the initializer.
decl_anchor = "@property(nonatomic, assign) NSRange previousSelectedRange;\n"
if source.count(decl_anchor) != 1:
    raise SystemExit("Unexpected upstream class extension.")
source = source.replace(decl_anchor, decl_anchor + "- (void)godot_mobile_dismissKeyboard:(UIBarButtonItem *)sender;\n", 1)
source = source.replace(anchor, anchor + addition, 1)
source = source.replace(method_anchor, method_anchor + method, 1)
path.write_text(source, encoding="utf-8")
print("Applied native keyboard dismissal accessory.")
