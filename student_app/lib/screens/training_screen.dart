import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:intl/intl.dart';
import 'dart:ui';
import '../services/api_service.dart';
import 'package:url_launcher/url_launcher.dart';
import '../widgets/student_app_bar.dart';

class TrainingScreen extends StatefulWidget {
  const TrainingScreen({super.key});

  @override
  State<TrainingScreen> createState() => _TrainingScreenState();
}

class _TrainingScreenState extends State<TrainingScreen> {
  List<dynamic> _sessions = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _fetchSessions();
  }

  Future<void> _fetchSessions() async {
    try {
      final sessions = await ApiService.getTrainingSessions();
      setState(() {
        _sessions = sessions;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Error loading training sessions: $e')),
      );
      setState(() => _isLoading = false);
    }
  }

  Future<void> _launchURL(String? urlString) async {
    if (urlString == null || urlString.isEmpty) return;
    final Uri url = Uri.parse(urlString);
    if (!await launchUrl(url, mode: LaunchMode.externalApplication)) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Could not launch $urlString')),
      );
    }
  }

  String _formatDate(String isoDate) {
    try {
      final date = DateTime.parse(isoDate).toLocal();
      return DateFormat('MMM d, yyyy • h:mm a').format(date);
    } catch (e) {
      return isoDate;
    }
  }

  Future<void> _registerForSession(int sessionId) async {
    setState(() => _isLoading = true);
    try {
      await ApiService.registerForTraining(sessionId);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Registered successfully!')),
      );
      _fetchSessions(); // Refresh to update is_registered status
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Registration failed: ${e.toString().replaceAll("Exception:", "")}'),
          backgroundColor: Colors.red,
          duration: const Duration(seconds: 4),
        ),
      );
      setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.transparent,
      appBar: const StudentAppBar(title: 'Placement Training', showBackButton: false),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _fetchSessions,
              child: _sessions.isEmpty
                  ? Center(child: Text('No training sessions available.', style: GoogleFonts.poppins()))
                  : ListView.builder(
                      padding: const EdgeInsets.all(16),
                      itemCount: _sessions.length,
                      itemBuilder: (context, index) {
                        final session = _sessions[index];
                        return Container(
                          margin: const EdgeInsets.only(bottom: 16),
                          decoration: BoxDecoration(
                            boxShadow: [
                              BoxShadow(
                                color: Colors.black.withOpacity(0.05),
                                blurRadius: 10,
                                spreadRadius: 2,
                              )
                            ]
                          ),
                          child: ClipRRect(
                            borderRadius: BorderRadius.circular(20),
                            child: BackdropFilter(
                              filter: ImageFilter.blur(sigmaX: 10, sigmaY: 10),
                              child: Container(
                                padding: const EdgeInsets.all(16),
                                decoration: BoxDecoration(
                                  color: Colors.white.withOpacity(0.6),
                                  borderRadius: BorderRadius.circular(20),
                                  border: Border.all(color: Colors.white.withOpacity(0.8), width: 1.5),
                                ),
                                child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                  children: [
                                    Expanded(
                                      child: Text(
                                        session['topic'] ?? 'Unknown Topic',
                                        style: GoogleFonts.poppins(fontSize: 18, fontWeight: FontWeight.bold),
                                      ),
                                    ),
                                    Chip(
                                      label: Text(
                                        session['category'] ?? 'Category',
                                        style: GoogleFonts.poppins(fontSize: 12, color: Colors.white),
                                      ),
                                      backgroundColor: Colors.indigoAccent,
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 8),
                                Row(
                                  children: [
                                    const Icon(Icons.person, size: 16, color: Colors.grey),
                                    const SizedBox(width: 4),
                                    Text(
                                      'Trainer: ${session['trainer_name'] ?? "N/A"}',
                                      style: GoogleFonts.poppins(fontSize: 14, fontWeight: FontWeight.w500),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 4),
                                Row(
                                  children: [
                                    const Icon(Icons.calendar_today, size: 16, color: Colors.grey),
                                    const SizedBox(width: 4),
                                    Text(
                                      _formatDate(session['date'] ?? ''),
                                      style: GoogleFonts.poppins(fontSize: 14, color: Colors.grey[700]),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 12),
                                Text(
                                  session['description'] ?? '',
                                  style: GoogleFonts.poppins(color: Colors.grey[800]),
                                ),
                                const SizedBox(height: 16),
                                Row(
                                  mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                                  children: [
                                    if (session['is_registered'] != true)
                                      Expanded(
                                        child: Padding(
                                          padding: const EdgeInsets.symmetric(horizontal: 4.0),
                                          child: ElevatedButton.icon(
                                            onPressed: () => _registerForSession(session['id']),
                                            icon: const Icon(Icons.app_registration, size: 16),
                                            label: Text('Register', style: GoogleFonts.poppins(fontSize: 12)),
                                            style: ElevatedButton.styleFrom(
                                              backgroundColor: Colors.indigo,
                                              foregroundColor: Colors.white,
                                            ),
                                          ),
                                        ),
                                      ),
                                    if (session['is_registered'] == true) ...[
                                      Expanded(
                                        child: Padding(
                                          padding: const EdgeInsets.symmetric(horizontal: 4.0),
                                          child: ElevatedButton.icon(
                                            onPressed: null,
                                            icon: const Icon(Icons.check_circle, size: 16),
                                            label: Text('Registered', style: GoogleFonts.poppins(fontSize: 12)),
                                            style: ElevatedButton.styleFrom(
                                              disabledBackgroundColor: Colors.grey[300],
                                              disabledForegroundColor: Colors.grey[700],
                                            ),
                                          ),
                                        ),
                                      ),
                                      if (session['study_material_link'] != null && session['study_material_link'].toString().isNotEmpty)
                                        Expanded(
                                          child: Padding(
                                            padding: const EdgeInsets.symmetric(horizontal: 4.0),
                                            child: ElevatedButton.icon(
                                              onPressed: () => _launchURL(session['study_material_link']),
                                              icon: const Icon(Icons.menu_book, size: 16),
                                              label: Text('Material', style: GoogleFonts.poppins(fontSize: 12)),
                                              style: ElevatedButton.styleFrom(
                                                backgroundColor: Colors.green,
                                                foregroundColor: Colors.white,
                                                padding: const EdgeInsets.symmetric(horizontal: 4.0),
                                              ),
                                            ),
                                          ),
                                        ),
                                      if (session['assessment_link'] != null && session['assessment_link'].toString().isNotEmpty)
                                        Expanded(
                                          child: Padding(
                                            padding: const EdgeInsets.symmetric(horizontal: 4.0),
                                            child: ElevatedButton.icon(
                                              onPressed: () => _launchURL(session['assessment_link']),
                                              icon: const Icon(Icons.assignment, size: 16),
                                              label: Text('Assessment', style: GoogleFonts.poppins(fontSize: 12)),
                                              style: ElevatedButton.styleFrom(
                                                backgroundColor: Colors.orange,
                                                foregroundColor: Colors.white,
                                                padding: const EdgeInsets.symmetric(horizontal: 4.0),
                                              ),
                                            ),
                                          ),
                                        ),
                                    ],
                                  ],
                                ),
                              ],
                            ),
                          ),
                        ),
                      ),
                    );
                  },
                    ),
            ),
    );
  }
}
