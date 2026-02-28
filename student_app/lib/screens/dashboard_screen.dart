import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../services/api_service.dart';
import '../widgets/app_drawer.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  List<dynamic> _drives = [];
  bool _isLoading = true;
  @override
  void initState() {
    super.initState();
    _fetchDrives();
  }

  Future<void> _fetchDrives() async {
    try {
      final drives = await ApiService.getDashboardDrives();
      setState(() {
        _drives = drives;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Error loading drives: $e')),
      );
      setState(() => _isLoading = false);
    }
  }

  Future<void> _apply(int driveId) async {
    try {
      await ApiService.applyToDrive(driveId);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Applied successfully!')),
      );
      _fetchDrives();
    } catch (e) {
      if (!mounted) return;
      // Refresh to update UI (switch back to 'Apply Now' if failed, though optimal UX would be optimistic update)
      // Here we just show the error.
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Application failed: ${e.toString().replaceAll("Exception:", "")}'),
          backgroundColor: Colors.red,
          duration: const Duration(seconds: 4),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('Placement Drives', style: GoogleFonts.poppins(fontWeight: FontWeight.bold)),
        backgroundColor: Colors.indigo,
        foregroundColor: Colors.white,
      ),
      drawer: const AppDrawer(currentRoute: 'Dashboard'),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _fetchDrives,
              child: _drives.isEmpty
                  ? Center(child: Text('No active drives found.', style: GoogleFonts.poppins()))
                  : ListView.builder(
                      padding: const EdgeInsets.all(16),
                      itemCount: _drives.length,
                      itemBuilder: (context, index) {
                        final drive = _drives[index];
                        return Card(
                          elevation: 3,
                          margin: const EdgeInsets.only(bottom: 16),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                          child: Padding(
                            padding: const EdgeInsets.all(16),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                  children: [
                                    Expanded(
                                      child: Text(
                                        drive['drive_name'],
                                        style: GoogleFonts.poppins(fontSize: 18, fontWeight: FontWeight.bold),
                                      ),
                                    ),
                                    Chip(
                                      label: Text(
                                        'On ${drive['drive_date']}',
                                        style: GoogleFonts.poppins(fontSize: 12, color: Colors.white),
                                      ),
                                      backgroundColor: Colors.indigoAccent,
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 8),
                                Text(
                                  'Position: ${drive['position']}',
                                  style: GoogleFonts.poppins(fontSize: 16, fontWeight: FontWeight.w500),
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  'Min CGPA: ${drive['minimum_cgpa'] ?? "N/A"}',
                                  style: GoogleFonts.poppins(color: Colors.grey[600]),
                                ),
                                const SizedBox(height: 12),
                                Text(
                                  drive['job_description'],
                                  maxLines: 2,
                                  overflow: TextOverflow.ellipsis,
                                  style: GoogleFonts.poppins(color: Colors.grey[800]),
                                ),
                                const SizedBox(height: 16),
                                SizedBox(
                                  width: double.infinity,
                                  child: ElevatedButton(
                                    onPressed: drive['is_applied'] == true
                                        ? null
                                        : () => _apply(drive['id']),
                                    style: ElevatedButton.styleFrom(
                                      backgroundColor: Colors.indigo,
                                      disabledBackgroundColor: Colors.grey,
                                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                                    ),
                                    child: Text(
                                      drive['is_applied'] == true ? 'Applied' : 'Apply Now',
                                      style: GoogleFonts.poppins(color: Colors.white),
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        );
                      },
                    ),
            ),
    );
  }
}
