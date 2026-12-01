// Present this before Main::setup so the first native editor owns the correct res://.
@interface GDMProjectBrowser : UITableViewController
@property(copy, nonatomic) NSArray<NSString *> *projects;
@property(copy, nonatomic) NSString *documents;
@property(copy, nonatomic) void (^openProject)(NSString *);
@end

@implementation GDMProjectBrowser
- (void)viewDidLoad {
	[super viewDidLoad];
	self.title = @"Projetos · Godot Mobile";
	self.navigationItem.rightBarButtonItem = [[UIBarButtonItem alloc] initWithTitle:@"Gerenciador completo" style:UIBarButtonItemStylePlain target:self action:@selector(openManager)];
	self.documents = NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES).firstObject.stringByResolvingSymlinksInPath;
	UILabel *hint = [[UILabel alloc] initWithFrame:CGRectMake(0, 0, 0, 46)];
	hint.text = @"  Abrir um projeto de Documentos";
	self.tableView.tableHeaderView = hint;
	NSString *base = self.documents;
	__weak GDMProjectBrowser *weakSelf = self;
	dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
		NSFileManager *fm = NSFileManager.defaultManager;
		NSMutableArray *found = [NSMutableArray array];
		NSDirectoryEnumerator<NSURL *> *entries = [fm enumeratorAtURL:[NSURL fileURLWithPath:base isDirectory:YES] includingPropertiesForKeys:@[NSURLIsDirectoryKey, NSURLIsSymbolicLinkKey] options:NSDirectoryEnumerationSkipsHiddenFiles | NSDirectoryEnumerationSkipsPackageDescendants errorHandler:nil];
		for (NSURL *url in entries) {
			@autoreleasepool {
				NSNumber *link = nil, *directory = nil;
				[url getResourceValue:&link forKey:NSURLIsSymbolicLinkKey error:nullptr];
				if (link.boolValue) { [entries skipDescendants]; continue; }
				[url getResourceValue:&directory forKey:NSURLIsDirectoryKey error:nullptr];
				if (!directory.boolValue) { continue; }
				NSString *config = [url.path stringByAppendingPathComponent:@"project.godot"];
				if ([fm fileExistsAtPath:config]) {
					[found addObject:url.path];
					[entries skipDescendants];
				}
			}
		}
		NSArray *projects = [found sortedArrayUsingSelector:@selector(localizedStandardCompare:)];
		dispatch_async(dispatch_get_main_queue(), ^{
			GDMProjectBrowser *browser = weakSelf;
			browser.projects = projects;
			[browser.tableView reloadData];
			if (!projects.count) { ((UILabel *)browser.tableView.tableHeaderView).text = @"  Use o gerenciador completo para criar ou importar."; }
		});
	});
}
- (void)openManager { if (self.openProject) { self.openProject(nil); } }
- (NSInteger)tableView:(UITableView *)tableView numberOfRowsInSection:(NSInteger)section { return self.projects.count; }
- (UITableViewCell *)tableView:(UITableView *)tableView cellForRowAtIndexPath:(NSIndexPath *)index {
	UITableViewCell *cell = [tableView dequeueReusableCellWithIdentifier:@"project"] ?: [[UITableViewCell alloc] initWithStyle:UITableViewCellStyleSubtitle reuseIdentifier:@"project"];
	NSString *path = self.projects[index.row];
	cell.textLabel.text = path.lastPathComponent;
	cell.detailTextLabel.text = [path substringFromIndex:self.documents.length + 1];
	cell.accessoryType = UITableViewCellAccessoryDisclosureIndicator;
	return cell;
}
- (void)tableView:(UITableView *)tableView didSelectRowAtIndexPath:(NSIndexPath *)index {
	NSString *path = self.projects[index.row].stringByResolvingSymlinksInPath;
	NSString *config = [path stringByAppendingPathComponent:@"project.godot"];
	if (![path hasPrefix:[self.documents stringByAppendingString:@"/"]] || ![NSFileManager.defaultManager isReadableFileAtPath:config]) { return; }
	if (self.openProject) { self.openProject(path); }
}
@end
