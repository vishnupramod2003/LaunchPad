import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../screens/dashboard_screen.dart';
import '../screens/login_screen.dart';
import '../screens/resume_screen.dart';
import '../screens/training_screen.dart';
import '../screens/alumni_connect_screen.dart';

class AppDrawer extends StatefulWidget {
  final String currentRoute;
  const AppDrawer({super.key, required this.currentRoute});

  @override
  State<AppDrawer> createState() => _AppDrawerState();
}

class _AppDrawerState extends State<AppDrawer> {
  String _username = 'Student';

  @override
  void initState() {
    super.initState();
    _loadUserData();
  }

  Future<void> _loadUserData() async {
    final prefs = await SharedPreferences.getInstance();
    setState(() {
      _username = prefs.getString('username') ?? 'Student';
    });
  }

  Future<void> _logout() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.clear();
    if (!mounted) return;
    Navigator.pushAndRemoveUntil(
      context,
      MaterialPageRoute(builder: (context) => const LoginScreen()),
      (route) => false,
    );
  }

  void _navigateTo(Widget screen, String routeName) {
    Navigator.pop(context); // Close drawer
    if (widget.currentRoute == routeName) return; // Don't push if already there
    Navigator.pushReplacement(context, MaterialPageRoute(builder: (context) => screen));
  }

  @override
  Widget build(BuildContext context) {
    return Drawer(
      child: ListView(
        padding: EdgeInsets.zero,
        children: [
          UserAccountsDrawerHeader(
            decoration: const BoxDecoration(color: Colors.indigo),
            accountName: Text(_username, style: GoogleFonts.poppins(fontWeight: FontWeight.bold)),
            accountEmail: const Text('Student Role'),
            currentAccountPicture: const CircleAvatar(
              backgroundColor: Colors.white,
              child: Icon(Icons.person, color: Colors.indigo),
            ),
          ),
          ListTile(
            leading: Icon(Icons.business_center, color: widget.currentRoute == 'Dashboard' ? Colors.indigo : Colors.grey[700]),
            title: Text('Placement Drives', style: GoogleFonts.poppins(
                fontWeight: widget.currentRoute == 'Dashboard' ? FontWeight.bold : FontWeight.normal,
                color: widget.currentRoute == 'Dashboard' ? Colors.indigo : Colors.black87,
            )),
            onTap: () => _navigateTo(const DashboardScreen(), 'Dashboard'),
          ),
          ListTile(
            leading: Icon(Icons.school, color: widget.currentRoute == 'Training' ? Colors.indigo : Colors.grey[700]),
            title: Text('Placement Training', style: GoogleFonts.poppins(
                fontWeight: widget.currentRoute == 'Training' ? FontWeight.bold : FontWeight.normal,
                color: widget.currentRoute == 'Training' ? Colors.indigo : Colors.black87,
            )),
            onTap: () => _navigateTo(const TrainingScreen(), 'Training'),
          ),
          ListTile(
            leading: Icon(Icons.forum, color: widget.currentRoute == 'Alumni' ? Colors.indigo : Colors.grey[700]),
            title: Text('Alumni Connect', style: GoogleFonts.poppins(
                fontWeight: widget.currentRoute == 'Alumni' ? FontWeight.bold : FontWeight.normal,
                color: widget.currentRoute == 'Alumni' ? Colors.indigo : Colors.black87,
            )),
            onTap: () => _navigateTo(const AlumniConnectScreen(), 'Alumni'),
          ),
          ListTile(
            leading: Icon(Icons.contact_page, color: widget.currentRoute == 'Resume' ? Colors.indigo : Colors.grey[700]),
            title: Text('My Resume', style: GoogleFonts.poppins(
                fontWeight: widget.currentRoute == 'Resume' ? FontWeight.bold : FontWeight.normal,
                color: widget.currentRoute == 'Resume' ? Colors.indigo : Colors.black87,
            )),
            onTap: () => _navigateTo(const ResumeScreen(), 'Resume'),
          ),
          const Divider(),
          ListTile(
            leading: const Icon(Icons.exit_to_app, color: Colors.red),
            title: Text('Logout', style: GoogleFonts.poppins(color: Colors.red)),
            onTap: _logout,
          ),
        ],
      ),
    );
  }
}
