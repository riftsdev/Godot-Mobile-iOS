// UIKit reports trackpad and mouse clicks as indirect-pointer touches.
// Preserve direct touches and supply Godot pixel coordinates for pointer events.
- (void)gdmMotion:(CGPoint)point relative:(CGPoint)relative {
	if (!Input::get_singleton()) { return; }
	Ref<InputEventMouseMotion> motion;
	motion.instantiate();
	Vector2 pos(point.x * self.contentScaleFactor, point.y * self.contentScaleFactor);
	Vector2 delta(relative.x * self.contentScaleFactor, relative.y * self.contentScaleFactor);
	motion->set_position(pos);
	motion->set_global_position(pos);
	motion->set_relative(delta);
	motion->set_relative_screen_position(delta);
	motion->set_button_mask(BitField<MouseButtonMask>(self.gdmButtons));
	Input::get_singleton()->parse_input_event(motion);
}

- (void)gdmHover:(UIHoverGestureRecognizer *)hover API_AVAILABLE(ios(13.4)) {
	if (self.gdmButtons || hover.state == UIGestureRecognizerStateEnded) { return; }
	CGPoint point = [hover locationInView:self];
	CGPoint previous = hover.state == UIGestureRecognizerStateBegan ? point : self.gdmLastPosition;
	self.gdmLastPosition = point;
	[self gdmMotion:point relative:CGPointMake(point.x - previous.x, point.y - previous.y)];
}

- (BOOL)gdmPointer:(UITouch *)touch event:(UIEvent *)event {
	if (@available(iOS 13.4, *)) {
		if (touch.type != UITouchTypeIndirectPointer || !Input::get_singleton()) { return NO; }
		CGPoint point = [touch locationInView:self];
		CGPoint previous = [touch previousLocationInView:self];
		self.gdmLastPosition = point;
		NSUInteger mask = touch.phase == UITouchPhaseCancelled ? 0 : (event.buttonMask & 7);
		MouseButton keys[] = { MouseButton::LEFT, MouseButton::RIGHT, MouseButton::MIDDLE };
		for (int i = 0; i < 3; ++i) {
			const NSUInteger bit = 1u << i;
			if (!((mask ^ self.gdmButtons) & bit)) { continue; }
			self.gdmButtons ^= bit;
			Ref<InputEventMouseButton> click;
			click.instantiate();
			Vector2 pos(point.x * self.contentScaleFactor, point.y * self.contentScaleFactor);
			click->set_position(pos);
			click->set_global_position(pos);
			click->set_button_index(keys[i]);
			click->set_button_mask(BitField<MouseButtonMask>(self.gdmButtons));
			click->set_pressed((mask & bit) != 0);
			click->set_double_click(touch.tapCount == 2);
			click->set_shift_pressed((event.modifierFlags & UIKeyModifierShift) != 0);
			click->set_alt_pressed((event.modifierFlags & UIKeyModifierAlternate) != 0);
			click->set_ctrl_pressed((event.modifierFlags & UIKeyModifierControl) != 0);
			Input::get_singleton()->parse_input_event(click);
		}
		if (touch.phase == UITouchPhaseMoved) {
			[self gdmMotion:point relative:CGPointMake(point.x - previous.x, point.y - previous.y)];
		}
		return YES;
	}
	return NO;
}
